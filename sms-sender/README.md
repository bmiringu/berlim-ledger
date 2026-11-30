# Berlim Homes SMS sender (Mspace)

A Google Apps Script on the Berlim Homes Google account. Every minute it sends the texts the
ledger has queued in Firestore (`sms` collection) through Mspace, and marks each Sent or Failed.

The Mspace username, API key and sender ID live only in the script's **Script properties**,
never in the website.

Setup: see the comment at the top of `Code.gs`.

## Automatic monthly billing (`AutoBill.gs`)

The same script creates each month's bills at midnight on the 1st and texts every tenant who owes
their bill at 8:00 am (retries at 3:00 am and 11:00 am do only what is still missing). It follows the
ledger's switches: Invoices > Monthly billing, and the bill-text checkbox under Admin > SMS.

`AutoBill.gs` is generated from the ledger, so the server bills exactly like "Generate / refresh invoices":

    python3 tools/build-autobill.py

Paste the result over `AutoBill.gs` in the Apps Script project. Setup (once): run `setupAutoBill`.
`previewBills` shows what would be billed and texted this month without saving anything.
