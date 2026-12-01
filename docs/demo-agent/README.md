# Demo the Bid Review Agent

Use this synthetic archive storage tender to show that a bidder can meet the numeric requirement and still need certificate follow-up. Each bidder and certificate is fictional.

1. Open the [hosted demo](https://gem-bidsure-ai.vercel.app/), sign in, and create a tender named **Archive Storage** with reference **DEMO-ARC-042**.
2. Upload the [tender PDF](01-storage-tender.pdf) in the tender's document repository. Select **Extract requirements** and approve the draft containing the ISO 9001 requirement.
3. Add a numeric requirement with description `Minimum Storage 4 TB`, metric `Storage`, minimum threshold `4`, and unit `TB`. The numeric fields let the verifier compare the offered capacity with the threshold.
4. Create the three bidders below. Select each bidder, upload its corresponding PDF in **Bidder submissions**, and select **Run bid review agent**.
5. Open the evidence for the numeric check and the ISO finding. The capacity appears on page 1. The certificate passage appears on page 2 for North and River.

| Bidder and PDF | Minimum storage | ISO evidence | Declared expiry |
| --- | --- | --- | --- |
| [North Archive Lab](02-bidder-current.pdf) | COMPLIANT at 8 TB | NEEDS MANUAL REVIEW, page 2 | 31 Dec 2099, page 2, date has not passed |
| [River Archive Lab](03-bidder-expired.pdf) | COMPLIANT at exactly 4 TB | NEEDS MANUAL REVIEW, page 2 | 1 Jan 2020, page 2, expired |
| [Vale Archive Lab](04-bidder-missing.pdf) | NON-COMPLIANT at 2 TB | MISSING | No declared expiry date found |

For a missing-input check, select any newly created bidder before its PDF is uploaded. The agent should prompt you to upload supporting PDFs.

To demonstrate the older flow on the same data, select River and click **Run verification**. That action saves the requirement findings and enables PDF or XLSX export. Then click **Run bid review agent** to show the input summary, the expired date on page 2, and suggested follow-up. The agent's run is read-only. The expiry check uses the date printed in the file. Issuer authenticity still requires review.

For a separate LLM demo, follow the [local Ollama setup](../../README.md#optional-local-llm-with-ollama). Create a tender with one manually added requirement named `ISO certificate` and leave the numeric fields empty. Upload the [original demo submission](../demo/02-bidder-pass.pdf) under a bidder and run the agent. This fixture was verified with Qwen2.5 0.5B through llama.cpp. Look for an **AI-highlighted evidence** block beneath the ISO finding if the model returns a quote the backend can verify. The hosted site performs the review checks without a model request.
