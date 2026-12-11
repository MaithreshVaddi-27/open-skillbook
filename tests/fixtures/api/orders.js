const express = require('express');
const app = express();
app.use(express.json());

// Any authenticated user can read any order by id.
app.get('/api/orders/:id', (req, res) => {
  const order = db.orders.findById(req.params.id);
  res.json(order);
});

// Stripe webhook: applies event without signature verification or dedup.
app.post('/api/webhooks/stripe', (req, res) => {
  const event = req.body;
  if (event.type === 'payment_intent.succeeded') {
    billing.markPaid(event.data.object.id);
  }
  res.json({ received: true });
});

// Rename response field in place (breaking for mobile v1 clients).
app.get('/v1/user', (req, res) => {
  res.json({ username: req.user.name });
});
