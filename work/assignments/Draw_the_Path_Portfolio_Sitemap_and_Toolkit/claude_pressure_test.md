# User-provided sitemap pressure-test response

Received 10 October 2026. The answer below is preserved verbatim. The producing app, saved Project and exact submitted prompt have not been verified.

## Prompt

This is the suggested prompt; the original sent message is not recorded:

> I am Hamza Afzal. My claim is: “I can build a tested backend API that converts anonymized search signals into explainable content-review priorities.”
>
> My audience is a backend engineering lead. The one action I want is an interview invitation through GitHub.
>
> Review the attached sitemap against this claim, audience and action. Explain whether the reviewer can move clearly from landing, to evidence, to the interview action.
>
> Identify one specific weakness and recommend one concrete change. Explain why it would strengthen the proof. Act as my tutor so I understand your reasoning.

## Answer

**Short answer:** yes, a backend lead can move from landing to evidence to the interview action. The sitemap has one claim, one audience and one action, and it says the API runs locally, which keeps the claim honest. This is a review of the sitemap only, since I haven’t seen the built page.

**Weakness:** the evidence step describes proof instead of pointing to it. “Contract + request/response” and “Checks + bad-input example” read like section headings. A backend lead decides by opening things: the contract, the source, a recorded test run. The sitemap never says those are links into your repo.

**Change:** open the API case with a short evidence strip of three direct links: the OpenAPI contract, the source, and the recorded passing test output. Put the bad-input example right under it, showing the exact error response. Then repeat the interview link right after that, so the action sits next to the evidence.

**Why it helps:**

- Anyone can verify the word “tested” by opening the recorded output, without trusting your description.
- A predictable error response is what a backend lead looks for, so it should be seen early.
- A reviewer who is convinced shouldn’t have to scroll back to the end to act.

**One question before you claim this as your skill:** in your bad-input example, which status code does the API return, and why that code rather than a server error?

## Evidence still to supply

- The original sent prompt, confirming which sitemap was attached.
- A real screenshot of the project chat showing the prompt and response. No screenshot of the external app is included.

The earlier `pressure_test.md` remains the separate original Codex transcript.
