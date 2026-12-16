/** @typedef {{key: string, label: string, unit?: string}} Column */
/** @typedef {{key: string, columns: Column[], rows: Record<string, unknown>[]}} ReportTable */
/** @typedef {{page: string, source_loaded: boolean, updated_at: string | null, tables: ReportTable[]}} Report */
/** @typedef {{required: boolean, role: ('owner' | 'manager' | 'analyst' | 'technical' | null)}} Session */

const reportPath = /^\/api\/(?:v1\/)?view\//;
const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const isTable = value => isObject(value) && typeof value.key === 'string' &&
  Array.isArray(value.columns) && value.columns.every(column => isObject(column) && typeof column.key === 'string') &&
  Array.isArray(value.rows);

/** @returns {Promise<Report | Session | any>} */
export async function request(url, options) {
  const response = await fetch(url, {headers: {Accept: 'application/json'}, ...options});
  if (!response.ok) {
    const result = await response.json().catch(() => ({}));
    throw Object.assign(new Error(typeof result.detail === 'string' ? result.detail : String(response.status)),
      {status: response.status, requestId: response.headers.get('x-request-id')});
  }
  const value = await response.json();
  if (!isObject(value) || (reportPath.test(url) && (typeof value.page !== 'string' ||
      typeof value.source_loaded !== 'boolean' || !Array.isArray(value.tables) || !value.tables.every(isTable)))) {
    throw new TypeError('Invalid data contract');
  }
  return value;
}
