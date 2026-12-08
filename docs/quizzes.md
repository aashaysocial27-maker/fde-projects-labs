# Quick checks

## Project 1

1. Saraswati's CFO asks for '99% accuracy'. What should you agree instead?
   - a) 99% field accuracy, measured on our test set
   - b) Targets they can see: share of invoices with no person, escaped errors per 1,000, cost per invoice, and turnaround
   - c) Whatever the model card says
   - d) No numbers until it's live

2. A scanned PDF arrives. Why does the regex template get nothing from it?
   - a) A scan is only pixels: there is no text layer to match
   - b) The regex is wrong
   - c) Scans are encrypted
   - d) Regex can't read rupees

3. The printed total is ₹90 more than lines + tax. What should the model output?
   - a) The correct total it computed
   - b) null
   - c) The printed total, exactly: the checks flag the mismatch and a person decides
   - d) The average

4. Haiku reading once let 2 errors through at every threshold. What fixed it?
   - a) A higher threshold
   - b) A longer prompt
   - c) Opus
   - d) A second, independent reading: disagreements lower confidence

5. The cascade sends only doubtful invoices to Sonnet. Why is it cheaper than Sonnet on everything?
   - a) Most invoices are easy: two Haiku readings cost a tenth of one Sonnet reading, and only the hard ones pay for Sonnet
   - b) Sonnet is cheaper in batches
   - c) Haiku is more accurate
   - d) It skips the checks

6. In September one supplier's auto rate fell from 74% to 14%. What most likely happened?
   - a) The model got worse
   - b) The rupee fell
   - c) The supplier changed its invoice design
   - d) DuckDB is wrong

7. Nobody looks at 73% of invoices. How do you keep proving it's still right?
   - a) Trust the test set from the pilot
   - b) Audit a random sample of auto-approved invoices every month and report the escaped-error rate with its range
   - c) Ask the model how confident it was
   - d) Wait for complaints

