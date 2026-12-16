"""Versioned source aliases and table grains. Only mapped fields enter the warehouse."""

from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class Column:
    kind: str
    aliases: tuple[str, ...]


@dataclass(frozen=True)
class Table:
    source: str
    grain: str
    fields: dict[str, Column]
    required: tuple[str, ...] = ("id",)
    relationship: dict[str, str] = field(default_factory=dict)
    nested: tuple[str, ...] = ()
    parent: str | None = None
    parent_key: str | None = None


def key(name):
    return re.sub(r"[^a-z0-9]", "", str(name).casefold())


def col(kind, aliases):
    return Column(kind, tuple(dict.fromkeys(key(alias) for alias in aliases.split("|"))))


def cols(data_type, **fields):
    return {name: col(data_type, name + "|" + aliases) for name, aliases in fields.items()}


ID = cols("id", id="key|_id|uuid")
NAME = cols("name", name="displayName|fullName|label")
DATE = cols("date", date="invoiceDate|invoice_date|date|transactionDate|createdAt|updatedAt")
DATE["date"] = col("date", "invoiceDate|invoice_date|date|transactionDate|createdAt|updatedAt")
DATE_STRICT = cols("date", date="date|transactionDate|createdAt|updatedAt")
PARTIES = cols("id", branch_id="branchId", customer_id="customerId", supplier_id="supplierId|vendorId")
FINANCIAL = cols("money", total="grandTotal|totalAmount|amount", paid="paidAmount|amountPaid", balance="remainingAmount|outstandingAmount|outstandingBalance")
CURRENCY = cols("code", currency="currencyCode|currency_code")
STATUS = cols("code", status="state")
FLAGS = cols("bool", archived="isArchived", is_draft="isDraft|draft")
DIM_BASE = ID | NAME | cols("bool", active="isActive") | cols("date", created_date="createdAt")
PAYMENT = ID | DATE_STRICT | CURRENCY | STATUS | cols("money", amount="paymentAmount|value") | cols(
    "code", payment_method="method|paymentType", source="sourceType"
) | cols("id", receipt_number="receiptNumber|receiptNo")
LINE = ID | NAME | cols("id", product_id="productId|itemId|skuId", location_id="locationId") | cols(
    "number", quantity="qty|units"
) | cols("money", unit_price="unitPrice|price", unit_cost="unitCost|costPrice|cost", discount="lineDiscount", total="lineTotal|amount|totalPrice") | cols(
    "bool", manual="isManual", track_stock="trackStock", restock="restocked"
)
TX_REQUIRED = ("id", "date")
STORES = {
    "users": ("users",),
    "customers": ("customers", "clients"),
    "products": ("products", "items", "catalog"),
    "categories": ("categories", "productCategories"),
    "sales": ("sales", "salesReps", "salesRepresentatives"),
    "suppliers": ("suppliers", "vendors", "importers"),
    "invoices": ("invoices", "salesInvoices"),
    "ledger": ("ledger", "ledgerEntries", "partyLedger"),
    "expenses": ("expenses", "operatingExpenses"),
    "returns": ("returns", "invoiceReturns", "salesReturns"),
    "notifications": ("notifications",),
    "audit": ("audit", "auditLog", "auditRecords"),
    "approvals": ("approvals", "approvalRequests"),
    "scheduledReports": ("scheduledReports",),
    "settings": ("settings",),
    "branches": ("branches", "stores"),
    "inventoryBalances": ("inventoryBalances", "inventory", "stockBalances"),
    "inventoryMovements": ("inventoryMovements", "movements", "stockMovements"),
    "stockTransfers": ("stockTransfers",),
    "cycleCounts": ("cycleCounts",),
    "treasuryAdditions": ("treasuryAdditions",),
    "partners": ("partners",),
    "partnerTransactions": ("partnerTransactions",),
    "supplierPurchases": ("supplierPurchases", "purchases", "purchaseInvoices"),
    "accountOffsets": ("accountOffsets",),
}
TABLES = {
    "customers": Table("customers", "One source customer", DIM_BASE | cols("id", branch_id="branchId"), ("id", "name"), {"branch_id": "branches"}),
    "products": Table("products", "One source product", DIM_BASE | cols("id", sku="productCode|code", category_id="categoryId", supplier_id="supplierId") | cols(
        "name", category="categoryName"
    ) | cols("money", unit_price="salePrice|price", unit_cost="costPrice|cost") | cols(
        "bool", track_stock="trackStock", needs_setup="needsSetup"
    ) | cols("number", low_stock="lowStock|reorderPoint"), ("id", "name"), {"category_id": "categories", "supplier_id": "suppliers"}),
    "categories": Table("categories", "One source product category", DIM_BASE, ("id", "name")),
    "sales": Table("sales", "One source sales representative", DIM_BASE | cols("id", branch_id="branchId") | cols("money", target="salesTarget"), ("id", "name"), {"branch_id": "branches"}),
    "suppliers": Table("suppliers", "One source supplier or importer", DIM_BASE | cols("code", type="partyType|supplierType"), ("id", "name")),
    "branches": Table("branches", "One source branch", DIM_BASE, ("id", "name")),
    "invoices": Table("invoices", "One current invoice header, including cancelled records", ID | DATE | PARTIES | FINANCIAL | STATUS | FLAGS | CURRENCY | cols(
        "id", invoice_number="number|invoiceNo", sales_rep_id="salesId|repId|representativeId", party_id="accountPartyId|partyId"
    ) | cols("name", recorded_sales_name="salesName|salesRepName|representativeName") | cols("code", party_type="accountPartyType|partyType") | cols(
        "money", subtotal="subTotal|itemsTotal", discount="discountAmount|invoiceDiscount", shipping="shippingCost|deliveryFee", tax="vat|taxAmount", return_profit_adjustment="returnProfitAdjustment"
    ) | cols("bool", amount_only="amountOnly", stock_applied="stockApplied", shipping_required="shippingRequired") | cols(
        "date", due_date="dueDate", created_date="createdAt", cancelled_date="cancelledAt"
    ), ("id", "date", "total", "status"), {"customer_id": "customers", "supplier_id": "suppliers", "branch_id": "branches", "sales_rep_id": "sales"}),
    "invoice_items": Table("invoices", "One current invoice line at the source array position", LINE | cols("id", invoice_id="invoiceId") | cols("money", original_price="originalPrice"), ("id", "quantity"), {"invoice_id": "invoices", "product_id": "products"}, ("items", "lines", "lineItems"), "invoices", "invoice_id"),
    "invoice_payments": Table("invoices", "One payment in the current invoice payment array", PAYMENT | cols("id", invoice_id="invoiceId"), ("id", "amount"), {"invoice_id": "invoices"}, ("payments", "receipts"), "invoices", "invoice_id"),
    "invoice_versions": Table("invoices", "One historical invoice version, with summary fields only", ID | cols(
        "number", version="revision"
    ) | cols("date", date="at|createdAt|updatedAt") | cols("id", invoice_id="invoiceId") | cols(
        "money", snapshot_subtotal="subtotal", snapshot_discount="discount", snapshot_total="total", snapshot_shipping="shippingCost"
    ) | cols("code", snapshot_status="status") | cols("number", snapshot_item_count="itemCount", snapshot_payment_count="paymentCount"), ("id",), {"invoice_id": "invoices"}, ("versions", "history"), "invoices", "invoice_id"),
    "purchases": Table("supplierPurchases", "One current supplier purchase header, including cancelled records", ID | DATE | PARTIES | FINANCIAL | STATUS | FLAGS | CURRENCY | cols(
        "id", purchase_number="number|purchaseNo"
    ) | cols("date", due_date="dueDate", created_date="createdAt", cancelled_date="cancelledAt"), ("id", "date", "total", "supplier_id"), {"supplier_id": "suppliers", "branch_id": "branches"}),
    "purchase_items": Table("supplierPurchases", "One purchase line at the source array position", LINE | cols("id", purchase_id="purchaseId"), ("id", "quantity"), {"purchase_id": "purchases", "product_id": "products"}, ("items", "lines", "lineItems"), "purchases", "purchase_id"),
    "purchase_payments": Table("supplierPurchases", "One payment in the current purchase payment array", PAYMENT | cols("id", purchase_id="purchaseId"), ("id", "amount"), {"purchase_id": "purchases"}, ("payments", "receipts"), "purchases", "purchase_id"),
    "returns": Table("returns", "One return or exchange record", ID | DATE_STRICT | PARTIES | STATUS | CURRENCY | cols(
        "id", invoice_id="invoiceId", invoice_number="invoiceNumber"
    ) | cols("code", type="returnType", party_type="partyType", payment_method="paymentMethod|method") | cols(
        "money", total="returnedValue", amount="amount", returned_value="returnedValue", replacement_value="replacementValue",
        returned_cost="returnedCost", replacement_cost="replacementCost", difference="difference", cash_amount="cashAmount", cash_effect="cashEffect", profit_effect="profitEffect"
    ), TX_REQUIRED, {"invoice_id": "invoices", "customer_id": "customers", "branch_id": "branches"}),
    "return_items": Table("returns", "One returned or replacement line at the source array position", LINE | cols(
        "id", return_id="returnId", line_key="lineKey"
    ) | cols("code", kind="operation"), ("id", "quantity"), {"return_id": "returns", "product_id": "products"}, ("returnedItems", "replacementItems", "items"), "returns", "return_id"),
    "expenses": Table("expenses", "One expense posting", ID | DATE_STRICT | PARTIES | CURRENCY | cols(
        "money", amount="cost|total|value"
    ) | cols("code", type="expenseType|category", payment_method="paymentMethod|method"), ("id", "date", "amount"), {"branch_id": "branches"}),
    "ledger": Table("ledger", "One ledger posting, separate from invoice payments", ID | DATE_STRICT | PARTIES | CURRENCY | cols(
        "id", invoice_id="invoiceId", purchase_id="purchaseId", party_id="accountPartyId|partyId", source_id="sourceId", receipt_number="receiptNumber"
    ) | cols("code", type="kind|entryType", party_type="partyType", source="postingSource", payment_method="method|paymentMethod") | cols(
        "money", amount="value", debit="debitAmount", credit="creditAmount", balance="runningBalance", treasury_effect="treasuryEffect"
    ) | cols("date", due_date="dueDate", recorded_date="recordedAt"), ("id", "date", "amount"), {"invoice_id": "invoices", "purchase_id": "purchases", "branch_id": "branches", "supplier_id": "suppliers", "customer_id": "customers"}),
    "inventory": Table("inventoryBalances", "One product-location balance snapshot", ID | DATE_STRICT | cols(
        "id", product_id="productId", branch_id="branchId", location_id="locationId"
    ) | cols("number", quantity="qty|stock|onHand") | cols("money", unit_cost="unitCost|costPrice"), ("id", "product_id", "quantity"), {"product_id": "products", "branch_id": "branches"}),
    "movements": Table("inventoryMovements", "One recorded movement at a product/location", ID | DATE_STRICT | cols(
        "id", product_id="productId", branch_id="branchId", location_id="locationId", reference="referenceId|reference"
    ) | cols("number", quantity="delta|qty", after_quantity="afterQty|afterQuantity") | cols(
        "money", unit_cost="unitCost|costPrice"
    ) | cols("code", type="movementType"), ("id", "date", "product_id", "quantity"), {"product_id": "products", "branch_id": "branches"}),
    "approvals": Table("approvals", "One approval record without requester, title or payload", ID | DATE_STRICT | STATUS | cols(
        "id", invoice_id="invoiceId"
    ) | cols("code", type="kind|approvalType"), ("id", "date", "status"), {"invoice_id": "invoices"}),
    "treasury_additions": Table("treasuryAdditions", "One documented treasury addition", ID | DATE_STRICT | CURRENCY | cols(
        "id", branch_id="branchId"
    ) | cols("code", type="kind", payment_method="method|paymentMethod") | cols("money", amount="value"), ("id", "date", "amount"), {"branch_id": "branches"}),
}
VIEWS = {
    "dim_customer": "customers", "dim_product": "products", "dim_supplier": "suppliers",
    "dim_branch": "branches", "dim_sales_representative": "sales", "fact_invoice_headers": "invoices",
    "fact_sales": "invoice_items", "fact_invoice_payments": "invoice_payments", "fact_invoice_versions": "invoice_versions",
    "fact_supplier_purchases": "purchases", "fact_purchase_lines": "purchase_items", "fact_purchase_payments": "purchase_payments",
    "fact_inventory_movements": "movements", "fact_inventory_snapshot": "inventory", "fact_returns": "returns",
    "fact_return_lines": "return_items", "fact_expenses": "expenses", "fact_ledger": "ledger",
    "fact_approvals": "approvals", "fact_treasury_additions": "treasury_additions",
}
SPECIAL_VIEWS = {
    "dim_date": "One date observed in an allowlisted event table",
    "dim_payment_method": "One observed payment method across invoices, purchases, expenses and ledger",
    "dim_category": "One recorded category plus a synthetic Unclassified member",
    "v_invoice_reconciliation": "One current invoice header with independent line and payment aggregates",
}
EXPECTED_COUNTS = {
    "users": 1, "customers": 44, "products": 181, "categories": 0, "sales": 6, "suppliers": 106, "invoices": 404,
    "ledger": 302, "expenses": 57, "returns": 1, "notifications": 404, "audit": 1222, "approvals": 1853,
    "scheduledReports": 0, "settings": 3, "branches": 3, "inventoryBalances": 181, "inventoryMovements": 256,
    "stockTransfers": 0, "cycleCounts": 0, "treasuryAdditions": 1, "partners": 0, "partnerTransactions": 0,
    "supplierPurchases": 72, "accountOffsets": 0,
}
INVOICE_STATES = {"new", "open", "approved", "pending", "paid", "partially paid", "partially_paid", "partiallypaid",
                  "completed", "issued", "posted", "final", "settled", "active", "cancelled", "draft", "void", "rejected", "refunded"}
