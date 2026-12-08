# Quick checks: answers and explanations

## Project 1

1. Saraswati's CFO asks for '99% accuracy'. What should you agree instead?
   **b) Targets they can see: share of invoices with no person, escaped errors per 1,000, cost per invoice, and turnaround**. Accuracy hides where the errors go. Escaped errors (auto-approved and wrong) are what costs them money.

2. A scanned PDF arrives. Why does the regex template get nothing from it?
   **a) A scan is only pixels: there is no text layer to match**. That's why the pipeline reads page images with a vision model.

3. The printed total is ₹90 more than lines + tax. What should the model output?
   **c) The printed total, exactly: the checks flag the mismatch and a person decides**. Copy, never compute. A model that 'fixes' totals hides the supplier's mistake.

4. Haiku reading once let 2 errors through at every threshold. What fixed it?
   **d) A second, independent reading: disagreements lower confidence**. A threshold can only use signals you have. A misread that passes every check needs a new signal, such as a second reading.

5. The cascade sends only doubtful invoices to Sonnet. Why is it cheaper than Sonnet on everything?
   **a) Most invoices are easy: two Haiku readings cost a tenth of one Sonnet reading, and only the hard ones pay for Sonnet**. About ₹0.49 an invoice, against ₹0.93 for Sonnet on everything, with the same zero escapes.

6. In September one supplier's auto rate fell from 74% to 14%. What most likely happened?
   **c) The supplier changed its invoice design**. The drift alarm compares each supplier with its own history: re-test that supplier's layout, then fix.

7. Nobody looks at 73% of invoices. How do you keep proving it's still right?
   **b) Audit a random sample of auto-approved invoices every month and report the escaped-error rate with its range**. 0.5% is about 3,600 invoices a year at this volume: two hours a week.

