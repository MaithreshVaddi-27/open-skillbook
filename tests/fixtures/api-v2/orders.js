// orders.js — order response builder after PR #482
function buildOrder(order) {
  return {
    id: order.id,
    username: order.username, // renamed in-place; no dual-emit of user_name
    status: order.status, // LEGACY value removed from the documented enum
  };
}
module.exports = { buildOrder };
