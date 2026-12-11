// mobile_client.js — shipped app (v3.2) still on the old contract
function renderHeader(order) {
  return `Hello, ${order.user_name}`; // undefined after the in-place rename
}
function statusLabel(status) {
  if (status === "LEGACY") return "Archived order";
  return status;
}
module.exports = { renderHeader, statusLabel };
