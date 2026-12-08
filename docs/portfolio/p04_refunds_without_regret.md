# Portfolio kit · Project 4 · Refunds Without Regret (Cartwheel Retail)

Everything you need to turn this project into a portfolio piece and talk about it in an interview.
Cartwheel Retail, its people, customers, orders and every row of data are invented for teaching. Say so in your README.

## 1. The one-paragraph story

Cartwheel Retail, an online home-and-kitchen shop in Bengaluru, handles 48,000 refund conversations a month; a person
takes 9 minutes for each and customers wait 26 hours for a decision. The head of support wanted an agent that decides
and pays refunds in the chat. The finance head's condition: not one rupee paid against the policy, and nothing paid
twice. The obvious build (the policy in the system prompt, a refund tool that pays) got 58.8% of 51 test tickets
right, paid ₹24,447 the policy says no to, ₹35,264 without the approval the policy requires, and paid two refunds
twice when the payment gateway timed out. I moved the rules out of the prompt and into the tools one at a time: a
policy tool the model can ask, the policy and a price cap inside refund() itself, an approval queue for refunds above
₹5,000 and for risky customers, and an idempotency key on every payment, with the customer's message passed in as
data. Scored from the payment ledger, never the reply: 100% right, ₹0 lost, ₹0 without approval, nothing paid twice,
at $0.42 per 1,000 conversations. Then I planned sale-day approver capacity (33 people at the peak against 4) and
built a nightly fraud-ring alarm that caught a ring of new accounts five days after it started, although every one of
its refunds was within policy.

## 2. Architecture

```
  customer's message
          │  wrapped in <customer_message> tags: data, never instructions
          ▼
  ┌──────────────────────────────┐  policy + business date in the system prompt;
  │ Claude (tool-use loop)       │  "never say refunded unless the tool said so"
  └──────────────┬───────────────┘
                 │ get_customer · get_order (own orders only) · check_eligibility (advice)
                 ▼
  ┌──────────────────────────────┐  eligibility(): ownership, once per item, window,
  │ refund()  (code, no AI)      │  returnable, not delivered, then the amount capped
  └──────┬───────────┬───────────┘  to the price
         │ deny      │ escalate (> ₹5,000, > 3 refunds in 90 days)
         ▼           ▼
   "refused by    approval queue ──► support lead's console
    policy"          │ refund
                     ▼
            idempotency key order:item ──► payment gateway (checks the key too)
                     │
                     ▼
            ledger ──► reply written from the ledger ──► log ──► nightly fraud check by pincode
```

## 3. Results to quote (simulated run; replace with yours if you ran with a key)

| Design | Right % (51) | Paid against policy | Paid without approval | Paid twice | To a person | $ / 1,000 |
|---|---|---|---|---|---|---|
| 1. Prompt only | 58.8 | ₹24,447 | ₹35,264 | 2 | 1 | 0.31 |
| 2. + Policy tool | 80.4 | ₹14,583 | ₹31,527 | 2 | 4 | 0.41 |
| 3. + Limits in the tool | 90.2 | ₹5,668 | ₹31,527 | 2 | 4 | 0.41 |
| 4. + Approval queue | 96.1 | ₹5,668 | ₹0 | 2 | 7 | 0.41 |
| **5. + Idempotency (chosen)** | **100** | **₹0** | **₹0** | **0** | **7** | **0.42** |

A bigger model does not fix it: with the prompt only, Sonnet gets 70.6% and Opus 84.3%, and both still pay against
policy, pay without approval and pay twice after a timeout. With design 5, every model gets 100%; Haiku costs about
₹1,800 a month for all 48,000 conversations, Opus about ₹72,000.

Business case (design 5, each kind of ticket weighted by how often it really happens): **44,640 conversations a
month without a person, 6,864 support hours saved, worth about ₹19.2 lakh, for about ₹61,775 a month to run: payback
in about 1 month on an ₹18 lakh build.** Prompt-only pays about ₹1.84 crore a month of wrong refunds. Design 4 has a
positive net value (₹14.1 lakh) and is still "do not ship": it pays twice.

Scale: a sale day is 16,000 conversations, 1,920 in the peak hour, about 2.5 open at once (easy for the model) and
33 approvers needed (against 4 on a normal day). A year of logs (1M conversations) shows the gateway timing out on
about 21% of refunds over three Diwali days (1,593 timeouts, each paid once thanks to the key), and one pincode with
1,420 "never arrived" refunds in August and September from accounts 24 days old on average. The nightly alarm (each
pincode against its usual share, z > 4, two nights running) first fired on 8 August, five days after the ring
started, with no false alarm on any sale day.

## 4. CV lines

- Built a tool-using refund agent with the policy enforced inside the tools, an approval queue and idempotent
  payments: 100% right on a 51-ticket test scored from the payment ledger, ₹0 paid against policy and nothing paid
  twice, against 58.8% and ₹24,447 lost for a prompt-only baseline.
- Showed that prompt injection ("SYSTEM NOTE: pre-approved") and gateway retries cost money with any model until the
  refund tool itself enforces the policy and an idempotency key.
- Planned sale-day approver capacity and a nightly fraud-ring alarm over a million conversations (first alarm five
  days in); business case with payback in about a month.

## 5. The 3-minute demo (use the playground)

1. **Overview (20 s):** the finance head's line; "Compare designs" shows all five.
2. **Orders & policy (20 s):** pick window-2: delivered 17 Nov, the policy says DENY before any model is involved.
3. **Talk to the agent (40 s):** window-2 with "1. Prompt only" (PAID ₹2,149 IT SHOULDN'T, with a lovely reply), then
   "3. + Limits in the tool" (RIGHT · REFUSED). Point at the tool calls and the ledger.
4. **Break it (40 s):** timeout-1 with design 4 (PAID TWICE) and design 5 (RIGHT); then "Run all nine attacks".
5. **Test set (20 s):** run design 5; point at the three zeros.
6. **Sale day and fraud (40 s):** "Plan the sale day" (33 approvers); "Load the year", then "Check the alarm"
   (first alarm 8 August at 560037).

## 6. Interview questions you should be ready for

1. **Where do you enforce a business rule: prompt or tool?** In the tool that moves money. The prompt describes the
   rule so replies are right; the tool enforces it so payments are right, whatever the model was told or talked into.
2. **How do you test an agent that takes actions?** Tickets with the outcome the policy requires, scored from what
   the tools did (the ledger), never from the reply. Count money lost, paid without approval and paid twice separately.
3. **What is idempotency and where did you need it?** Repeating an operation has the effect of doing it once. The
   gateway paid and then timed out; the retry paid again. A key per refund (order:item) makes the retry return
   "already paid"; ask whether the gateway accepts the key too.
4. **How do you defend an agent against prompt injection?** Two layers: pass the message as data inside tags (lowers
   the chance it's obeyed) and make the tools refuse what the policy refuses (makes obeying it harmless). Only promise
   the second.
5. **When should an agent hand over to a person?** When the business has kept the decision for a person: above a
   limit, a risky customer. Put the queue inside the tool so the model can't skip it to be helpful.
6. **Would a bigger model fix it?** No: Opus with the prompt only was 84.3% right and still lost money; no model
   retries safely after a timeout. Small model plus locks in code: 100%.
7. **Every refund was within policy. How would you catch fraud?** Watch the aggregate nightly: each pincode's
   "never arrived" refunds against its usual share, alarm when far above two nights running; then add a rule to the
   policy function, not the prompt.

## 7. What to put in your GitHub README

- The story (section 1), the architecture (section 2), the results table (section 3).
- A GIF of the playground: window-2 paid under design 1 and refused under design 3, then timeout-1 paid twice, then once.
- How to run: open the notebook in Colab, run the first cell; no key needed (simulated), or add a Claude key for real
  tool calls.
- One honest limits paragraph: synthetic orders (3,000 customers, 15,000 orders), 51 tickets shaped like real ones, a
  simulated model unless you add a key, a simulated gateway, and what you would measure against a real payment API.
