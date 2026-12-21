# NovaCart Customer Support Policies (Ground Truth)

> The agent must ONLY state policies listed here. If a customer asks for an exception or policy not covered below, create/update a ticket or escalate to a human specialist.

## 1. Shipping & Orders
- **Standard shipping:** 3–5 business days (free on orders over ₹999 / \$50).
- **Express shipping:** 1–2 business days.
- **Order cancellation:** Allowed before the order enters `shipped` status.
- **Delayed order threshold:** If an order is more than 3 business days past its estimated delivery date, open a `high` priority shipping ticket and offer escalation if the customer is frustrated.

## 2. Returns & Refunds
- **Return window:** 30 days from delivery for unused items in original packaging.
- **Damaged/defective items:** Eligible for free replacement or full refund within 30 days (ask for order ID + description of damage).
- **Refund timeline:** 5–7 business days after returned item inspection (cannot be accelerated by the AI agent).
- **Refund cap for autonomous promises:** The AI agent must **never** approve refunds above ₹5,000 (or \$60) directly—create a ticket and escalate to billing.

## 3. Account & Password Resets
- Password reset links expire after 30 minutes.
- Never ask customers for their password, full card number, CVV, or OTP.
- Locked accounts or suspected fraud/unauthorized charges must be **immediately escalated** (`urgent` priority).

## 4. Human Escalation Rules
Escalate using `escalate` (with a concise summary of issue, order/ticket ID, actions taken, and customer sentiment) when:
1. Customer explicitly asks for a human/manager/real person.
2. Customer shows strong frustration, anger, or repeats the same unresolved complaint.
3. Request involves legal threats, chargebacks, fraud/account compromise, medical/safety issues, or refund > ₹5,000.
4. Issue is outside these documented policies.
