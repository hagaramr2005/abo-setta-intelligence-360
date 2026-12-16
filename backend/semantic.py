"""Registry for auditable measures and measures awaiting source coverage."""

from typing import Literal

from pydantic import BaseModel

from .views import display_page


class Definition(BaseModel):
    id: str
    name: str
    name_ar: str
    formula: str
    source: str
    fields: list[str]
    filters: list[str]
    unit: Literal["EGP", "count", "percent", "days", "ratio"]
    grain: str
    limitation: str
    report: str | None = None
    key: str | None = None


SALES = ["start", "end", "branch", "category", "product", "customer", "representative", "status"]
PURCHASE = ["start", "end", "branch", "category", "product", "supplier", "status"]
STOCK = ["start", "end", "branch", "category", "product", "supplier"]
REGISTRY = {}


def define(id, name, name_ar, unit, source, fields, filters, grain, formula, limitation, report=None, key=None):
    REGISTRY[id] = Definition(id=id, name=name, name_ar=name_ar, unit=unit, source=source, fields=fields.split(),
                              filters=filters, grain=grain, formula=formula, limitation=limitation, report=report, key=key or id)


define("gross_revenue", "Gross merchandise revenue", "المبيعات قبل خصم الفاتورة", "EGP", "fact_invoices", "subtotal", SALES, "invoice",
       "Sum eligible customer invoice merchandise subtotals", "Shipping and tax are excluded.", "sales", "gross")
define("revenue", "Recognized merchandise revenue", "إيراد البضائع بعد الخصم", "EGP", "fact_invoices", "subtotal discount", SALES, "invoice",
       "Sum subtotal less invoice discount", "Scoped item amounts require reconciled invoice lines.", "executive")
define("net_sales", "Net sales", "صافي المبيعات بعد المرتجعات", "EGP", "fact_invoices fact_returns", "subtotal discount returned_value replacement_value", SALES, "invoice and return event",
       "Recognized merchandise revenue less signed supported return adjustments", "Unavailable when a selected return cannot be allocated.", "executive")
define("average_order", "Average transaction value", "متوسط قيمة طلب العميل", "EGP", "fact_invoices", "subtotal discount invoice_id", SALES, "invoice",
       "Recognized merchandise revenue divided by eligible customer invoice count", "No value when the denominator is zero.", "executive")
define("cogs", "Recorded cost of goods sold", "تكلفة البضائع المباعة المغطاة", "EGP", "fact_invoice_items", "unit_cost quantity", SALES, "invoice item",
       "Sum transaction cost multiplied by quantity on supported lines", "Partial coverage is shown separately from whole-business cost.", "finance", "costed_cogs")
define("costed_profit", "Gross profit on costed lines", "الربح الإجمالي للبنود المغطاة", "EGP", "fact_invoice_items", "line_total unit_cost quantity", SALES, "invoice item",
       "Net merchandise sales on costed lines minus recorded sale cost", "Uncosted lines and operating expenses are excluded.", "finance")
define("margin", "Gross margin", "هامش الربح الإجمالي", "percent", "fact_invoice_items", "line_total unit_cost quantity", SALES, "invoice item",
       "Gross profit divided by merchandise sales", "Requires complete recorded transaction cost coverage.", "executive")
define("net_profit", "Net profit", "صافي الربح", "EGP", "fact_invoice_items fact_expenses", "unit_cost quantity amount", SALES, "period",
       "Revenue less returns, COGS and operating expenses", "Complete recognized cost and expense coverage is unavailable.")
define("stock_exposure", "Inventory reference value", "القيمة المرجعية للمخزون", "EGP", "fact_inventory dim_product", "quantity unit_cost", STOCK, "product and location",
       "Latest recorded quantity multiplied by positive master reference cost", "An estimate without booked historical valuation.", "executive")
define("dead_stock_value", "Dead stock value", "قيمة المخزون الراكد", "EGP", "fact_inventory fact_invoice_items", "quantity unit_cost product_id", STOCK, "product",
       "Verified inactive stock units multiplied by supported unit cost", "Absence of a linked sale cannot establish dead stock.")
define("turnover", "Stock turnover", "دوران المخزون", "ratio", "fact_inventory fact_invoice_items", "unit_cost quantity date", STOCK, "product and period",
       "Recorded period COGS divided by time-average booked inventory value", "Historical costed stock snapshots are unavailable.")
define("sell_through", "Sell-through rate", "نسبة تصريف المخزون", "percent", "fact_movements fact_invoice_items", "product_id quantity date", STOCK, "product and period",
       "Verified units sold divided by units available for sale", "Opening stock and complete inventory-unit demand coverage are unavailable.")
define("stock_coverage", "Stock coverage", "مدة تغطية المخزون", "days", "fact_inventory fact_invoice_items", "quantity product_id date", STOCK, "product",
       "Latest units divided by verified sale units per observed active sales day", "See product-level coverage where demand linkage supports it.")
define("stock_risk", "Potential stockouts", "الأصناف المعرضة للنفاد", "count", "fact_inventory fact_invoice_items", "quantity product_id date", STOCK, "product",
       "Count products whose supported stock coverage is within assumed lead time", "A physical count and lead-time confirmation are required.")
define("vendor_spend", "Purchase costs", "نفقات المشتريات المؤهلة", "EGP", "fact_purchases fact_purchase_items", "total purchase_id", PURCHASE, "purchase document",
       "Record total of eligible purchase documents or scoped item expenditure", "Supplier account documents stay separate from purchase expenditure.", "executive")
define("receivables", "Open invoice balances", "الأرصدة المفتوحة للعملاء", "EGP", "fact_invoices fact_invoice_payments", "total amount", SALES, "invoice",
       "Sum positive billed less recorded linked receipts", "Independent ledger settlements need review.", "executive")
define("payables", "Accounts payable", "التزامات الموردين", "EGP", "fact_purchases fact_purchase_payments", "total amount", PURCHASE, "purchase document",
       "Sum reconciled supplier liabilities after payments", "Purchase balances are visible separately from reconciled supplier liabilities.")
define("ledger_treasury", "Recorded ledger treasury effect", "أثر دفتر الأستاذ على الخزينة", "EGP", "fact_ledger", "treasury_effect", ["start", "end"], "posting",
       "Sum signed observed ledger treasury effects", "Separate from document collections and consolidated cash flow.", "finance")
define("cash_flow", "Consolidated cash flow", "التدفق النقدي الموحد", "EGP", "fact_ledger fact_invoice_payments fact_purchase_payments", "amount treasury_effect", ["start", "end"], "period",
       "Net reconciled cash receipts and disbursements", "Document and ledger overlaps require confirmation.")
define("period_growth", "Comparable sales growth", "نمو المبيعات لفترة مماثلة", "percent", "fact_invoices", "date subtotal discount", SALES, "period",
       "Current less prior same-duration sales divided by prior sales", "Both periods must be inside observation coverage.")
define("lead_time", "Supplier lead time", "مهلة توريد المورد", "days", "fact_purchases", "order_date receipt_date supplier_id", PURCHASE, "purchase and receipt",
       "Elapsed days from order to receipt", "Reliable order-to-receipt pairs are unavailable.")


def snapshot(report):
    output = {}
    page_metrics = {}
    for identifier, definition in REGISTRY.items():
        value = None
        if report.state.get("source_loaded") and definition.report:
            if definition.report not in page_metrics:
                page_metrics[definition.report] = {item["key"]: item["value"] for item in display_page(report, definition.report)["kpis"]}
            value = page_metrics[definition.report].get(definition.key)
        if report.state.get("source_loaded") and identifier == "period_growth":
            value = report.comparable()
        if report.state.get("source_loaded") and identifier == "stock_risk":
            value = sum(row["review"] == "Potential stockout" for row in report.stock_rows)
        output[identifier] = {"definition": definition, "value": value,
                              "freshness": report.state.get("data_freshness"), "available": value is not None}
    return output
