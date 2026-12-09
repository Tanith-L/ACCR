# RheumNotes: Outside Services, Licensing and Commercial Use

Prepared for the client meeting with the Altoona Center for Clinical Research (ACCR) · December 2, 2026

> This summarizes the providers' published terms as the team read them on November 18 and December 2, 2026. It is **not legal advice**. Please have ACCR's or CMU's legal or compliance contact confirm it before any use with patients or any commercial release.

## 1. Summary

- RheumNotes uses **four outside services**: one for the chatbot's answers, one for the read-aloud voice, one for search inside the chatbot, and one tool that made the narration for the lesson videos.
- **For the current proof-of-concept demo, every service is acceptable.** Nothing patients type is stored, and Rheumy is shown only to the team and the client.
- **Two items must change before real patients or a commercial release:**
  1. **Chatbot answers (Groq).** Groq's terms say the service is "not for consumer use" and "should not be used for medical … advice". Its health-data agreement (BAA) does not cover the free plan we use. **We recommend moving to a provider that offers a BAA before patient use.**
  2. **Lesson video narration.** It was made with an unofficial tool that has no commercial licence. **The narration should be regenerated** through Microsoft's official, paid speech service. The voice (Ava) and the videos stay the same.
- **Moving is cheap and quick.** Azure OpenAI serves the same model we use now (`gpt-oss-120b`), so answers should stay much the same. Answers cost about **$1 per 1,000 questions**; a pilot of about 1,000 questions a month, read-aloud and hosting included, comes to **under $40 a month**. The move takes about **2–3 days of team work**, including re-voicing the videos, plus ACCR's paperwork (sections 5 and 6).
- The read-aloud voice (Azure AI Speech) and the search model (gte-small) can be used commercially. The one condition is that users are told the voice is AI-generated.

## 2. The services we use

| What it does | Service and plan | Cost today | Commercial use | Fine for the demo? | Fine for patients / a commercial release? |
|---|---|---|---|---|---|
| Writes the chatbot's answers | **Groq API**, model `gpt-oss-120b`, Free plan | Free | The model is open source (Apache-2.0) and the API terms allow apps for end users, **but** see section 3.1 | Yes | **No.** Change provider or sign a paid plan and BAA |
| Reads chatbot answers aloud (voice "Ava") | **Microsoft Azure AI Speech**, free F0 tier | Free up to 0.5 M characters/month | Allowed. AI voice must be disclosed | Yes | Yes, with an "AI voice" notice. Paid tier for real traffic |
| Finds the lesson passages each answer is based on | **gte-small** embedding model, built into Supabase | Included in Supabase | Allowed (MIT licence) | Yes | Yes |
| Narrated the lesson videos (voice "Ava") | **edge-tts**, an unofficial open-source tool that uses Microsoft Edge's Read Aloud voice | Free | **Not licensed** for commercial use | Yes, for internal demo | **No.** Regenerate through Azure AI Speech |

The app stores its content in **Supabase** (database, search and server functions, free plan). Supabase is our hosting platform, not an AI model, so it isn't covered in detail here.

## 3. Details by service

### 3.1 Groq: chatbot answers

What Groq's terms allow and require ([Services Agreement](https://console.groq.com/docs/legal/services-agreement), last modified June 22, 2026):

| Topic | What the terms say |
|---|---|
| Building an app on it | Allowed: customers may "make the Cloud Services and AI Model Services available to End Users through your Customer Applications." |
| Consumer use | "Cloud Services and the AI Model Services under this Agreement are **not for consumer use**." |
| Medical use | "The AI Model Services **should not be used for medical, legal, financial, or other professional advice**." |
| Age | Users must be 18 or older. |
| Health data (PHI) | Prohibited unless covered by Groq's Business Associate Addendum (BAA). |
| BAA eligibility ([BAA](https://console.groq.com/docs/legal/customer-business-associate-addendum), effective Oct 15, 2025) | Only for HIPAA covered entities or business associates with a signed agreement. It **excludes services "provided for free or at no additional charge"**, so our free plan is not covered. |
| Training on our data | Not allowed: "Groq is not permitted to use Inputs or Outputs for training". |
| Data retention | None by default for chat requests; logs kept up to 30 days; Zero Data Retention can be turned on. |
| Free plan limits | About 30 requests/minute and 1,000 requests/day for this model. Enough for a demo, too low for real use. |
| The model itself | `gpt-oss-120b` is open source under Apache-2.0, which allows commercial use. |

**What this means:** Rheumy teaches from lessons; it doesn't diagnose or advise. It also gives a fixed "call 911" reply in emergencies and removes personal details before anything is sent. That makes it a reasonable fit for a demo. A public app for patients, though, is consumer use in a medical setting, and patients may type health details even when asked not to. The free plan can't be covered by a BAA, so **Groq on the free plan should not be used with patients.**

### 3.2 Microsoft Azure AI Speech: read-aloud voice

- Using a stock voice such as Ava needs **no registration or approval** ([transparency note](https://learn.microsoft.com/en-us/legal/cognitive-services/speech-service/text-to-speech/transparency-note), updated Nov 24, 2026). Approval is required only for custom or cloned voices, which we don't use.
- **AI voice must be disclosed:** Microsoft's [AI Code of Conduct](https://learn.microsoft.com/en-us/legal/ai-code-of-conduct) requires telling users about "the synthetic nature of generated voices". **The chatbot screen does not say this yet. We will add a short "Read aloud by an AI voice" note.**
- The free tier is not limited to testing in the pages we read. It is capped at 0.5 million characters a month and 20 requests a minute, so a real release would move to the paid tier ([pricing](https://azure.microsoft.com/en-us/pricing/details/speech/)).
- Microsoft does not train on the text we send. The rights to use the audio come from Microsoft's general [Product Terms](https://www.microsoft.com/licensing/terms), which we have not reviewed in detail.

### 3.3 gte-small: search inside the chatbot

- Open-source model under the **MIT licence**, which allows commercial use ([model card](https://huggingface.co/Supabase/gte-small)).
- Runs inside our own Supabase project, so no text goes to another company.

### 3.4 edge-tts: lesson video narration

- The lesson videos were narrated with **edge-tts**, a free open-source tool that uses the voice behind Microsoft Edge's "Read Aloud" feature.
- That voice service is part of the Edge browser. It is not a public API, and Microsoft grants **no licence to use it in other products**. It is fine for internal drafts but not for a released app.
- **Fix:** regenerate the narration with the official Azure AI Speech service (section 3.2), using the same Ava voice. The script is already written, and the cost is small: all the narration together is far below one month of the free allowance. The videos would look and sound the same.

## 4. Should we replace Groq?

**Our recommendation:** keep Groq for the capstone demo. **Before any patient use, move the chatbot to a provider that offers a BAA**, and have ACCR's compliance contact review it.

Every major AI provider says its models are not for diagnosis or treatment decisions. Changing provider won't remove that, and Rheumy is built to teach, not advise. What a change gives us is a **signed health-data agreement (BAA)**, **terms that allow consumer apps**, and **capacity for real use**.

| Option | BAA for health data | Training on our data | Price per 1M tokens (input / output) | Effort to switch | Notes |
|---|---|---|---|---|---|
| **Groq, free plan** (current) | No: free plans are excluded | No | Free (about 1,000 requests/day) | None | Demo only. |
| **Groq, paid Developer plan** | Possible, for HIPAA covered entities or business associates with a signed agreement | No | $0.33 / $0.71 for `gpt-oss-120b` | Very small: add a card | The "not for medical advice" and "not for consumer use" clauses still apply. |
| **Microsoft Azure OpenAI** (recommended) | Microsoft offers a HIPAA BAA for in-scope Azure services; **Azure OpenAI's inclusion still has to be confirmed** | No: prompts and answers "are NOT used to train" the models | **Same model, `gpt-oss-120b`: $0.15 / $0.60** (global) or $0.165 / $0.66 (US-only processing). Optional stronger model `gpt-4.1-mini`: $0.40 / $1.60 | Small: the same type of interface, so mostly a settings change | We already use Azure for the voice, so it's one vendor and one agreement. Abuse monitoring is on by default and may flag messages for human review. |
| **Amazon Bedrock** | Yes: listed as HIPAA-eligible (AWS list updated Nov 16, 2026); a BAA must be signed first | Not yet checked | `gpt-oss-120b` is listed at about $0.15 / $0.62 (Sydney region; US price to confirm) | Moderate: a different interface and sign-in method | A good choice if ACCR already uses AWS. |
| **Run an open model ourselves** | Not needed: no outside company sees the data | None | No per-use fee, but a GPU server costs hundreds of dollars a month or more | Large | Needs an always-on server, which the project has avoided. |

A "token" is about ¾ of a word. Prices are list prices checked on December 2, 2026 (Azure from Microsoft's public price list, Groq from its models page) and may change.

## 5. Estimated costs

### What one question uses

Each Rheumy question sends the instructions, up to 8 earlier chat turns, and 6 passages from the lessons and source documents. That is about **3,000 tokens in**. The answer is capped at 700 tokens, about **500 tokens out** on average. A read-aloud answer is about **800 characters** of speech.

### Monthly estimates

| Item | Price | 1,000 questions / month | 10,000 questions / month |
|---|---|---|---|
| Answers: Azure OpenAI, `gpt-oss-120b` (recommended) | $0.15 / $0.60 per 1M tokens | **≈ $0.75** | **≈ $7.50** |
| Answers: Azure OpenAI, `gpt-4.1-mini` (if a stronger model is wanted) | $0.40 / $1.60 per 1M tokens | ≈ $2 | ≈ $20 |
| Answers: Groq paid plan, `gpt-oss-120b` | $0.33 / $0.71 per 1M tokens | ≈ $1.35 | ≈ $13.50 |
| Read aloud: Azure Speech, paid standard tier (assuming every answer is read aloud) | $15 per 1M characters | ≈ $12 | ≈ $120 |
| Read aloud: Azure Speech, free tier | 0.5M characters/month free (about 600 read-aloud answers) | $0 if under about 600 read-alouds; otherwise paid tier | Over the limit: paid tier needed |
| Supabase (database, search, server functions) | Free plan, or Pro at $25/month (2M function calls included) | $0–$25 | $25 |

- **Read-aloud is the largest cost**, because speech is priced per character. In practice only some answers are read aloud, so the real figure should be lower.
- **One-time: regenerating the video narration.** All 24 lesson videos together have about 27,000 characters of narration. That fits inside the free tier, or costs **about $0.40** on the paid tier.
- **Likely total for a pilot of about 1,000 questions a month: under $40 a month**, most of it Supabase Pro and read-aloud. The answers themselves cost about $1.
- What these estimates leave out: a BAA can require a particular plan or agreement with Microsoft or AWS, and that should be confirmed. If the database itself must be covered by a BAA, Supabase offers HIPAA support only on higher-priced plans; we have not checked those prices.

## 6. How we would move to another service

### Recommended path: Azure OpenAI

The chatbot server already talks to Groq through the standard "OpenAI-style" chat interface, and Azure OpenAI uses the same one. So the change is mostly settings, not a rewrite. The app on the phone does not change.

| Step | Who | What | Time |
|---|---|---|---|
| 1 | ACCR / CMU | Choose whose Azure account pays (pay-as-you-go), and confirm with Microsoft that the HIPAA BAA covers Azure OpenAI and Azure AI Speech for ACCR. | ACCR's process |
| 2 | Team | In the Azure portal, create an Azure OpenAI (AI Foundry) resource in a US region (e.g. East US 2) and deploy `gpt-oss-120b`. Pick "Data Zone US" if processing must stay in the US. | 1 hour |
| 3 | Team | Change the chatbot server (`rheumy-chat`) so the provider's address, key and model come from settings instead of being fixed to Groq. Then the provider can change again later with no code change. Update the tests. | Half a day |
| 4 | Team | Store the new key and settings as Supabase secrets, redeploy the server function (`supabase functions deploy rheumy-chat`) and run our smoke test (`rheumy_smoke.py`), which checks answers, citations, the emergency reply and the voice. | 1 hour |
| 5 | Team + client | Ask the same set of test questions on both providers and compare the answers before switching for good. Then remove the Groq key. | Half a day |
| 6 | Team | Move Azure Speech from the free tier to the paid standard tier (a setting on the same resource), and add the "AI voice" notice in the chat. | 1 hour |
| 7 | Team | Regenerate the lesson video narration through Azure Speech with the same Ava voice, re-render the 24 videos and check them. | About 1 day |

**Total team effort: about 2–3 days**, most of it testing and the videos. ACCR's paperwork (step 1) is likely to take the longest.

**Rollback:** keep the Groq settings until the client approves the new answers. Switching back is a change of settings and a redeploy, a few minutes.

### Alternative: Amazon Bedrock

1. ACCR signs the AWS BAA (through AWS Artifact) and turns on access to the chosen model in the Bedrock console.
2. Create an AWS sign-in for the chatbot server with access to Bedrock only.
3. Adapt `rheumy-chat` to Bedrock's interface and AWS's request signing (more change than Azure), and update the tests.
4. Store the secrets, redeploy and run the smoke test, as above.

**Total team effort: about 3–5 days.** The read-aloud voice would stay on Azure, or move to Amazon Polly, which has different voices, so Ava would be lost.

### Staying on Groq (paid plan)

Add a payment method in the Groq console. No code change is needed. This lifts the usage limits, but the "not for consumer use" and "not for medical advice" terms stay, and a BAA requires a signed agreement with Groq.

## 7. Decisions for the client

1. **Is Groq on the free plan acceptable for demos only?** Recommendation: yes.
2. **Which provider should the patient-facing version use?** Recommendation: Azure OpenAI with the same `gpt-oss-120b` model, after confirming its BAA coverage. Amazon Bedrock is the alternative if ACCR uses AWS.
3. **Who pays for and owns the accounts** (Azure, Supabase) after the capstone ends? The expected cost for a pilot is under $40 a month.
4. **Who at ACCR reviews the BAA and the health-data rules?** Is ACCR a HIPAA covered entity for this app?
5. **Approve regenerating the video narration** through the official Azure service before release.

## 8. Already in place

- **No PHI by design:** the app stores no names, emails, symptoms or patient text. The chatbot removes personal details before sending a question and asks users not to type them.
- **Emergency safety:** emergency phrases get a fixed "call 911" reply, and no AI model is called.
- **Citations:** every answer shows which lesson or source document it came from.
- **Clearly labeled demo:** the chatbot states that the content is not yet clinically reviewed and that it cannot give medical advice.
- **Keys kept server-side:** provider keys never go in the app; only Supabase's public key does.

## Sources

| Source | Date |
|---|---|
| [Groq Services Agreement](https://console.groq.com/docs/legal/services-agreement) | Last modified June 22, 2026 |
| [Groq Business Associate Addendum](https://console.groq.com/docs/legal/customer-business-associate-addendum) | Effective Oct 15, 2025 |
| [Groq: Your Data](https://console.groq.com/docs/your-data) | Undated |
| [gpt-oss-120b model card](https://huggingface.co/openai/gpt-oss-120b) | Apache-2.0 |
| [Azure AI Speech transparency note](https://learn.microsoft.com/en-us/legal/cognitive-services/speech-service/text-to-speech/transparency-note) | Updated Nov 24, 2026 |
| [Microsoft AI Code of Conduct](https://learn.microsoft.com/en-us/legal/ai-code-of-conduct) | May 1, 2026 |
| [Azure Speech quotas and limits](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits) | Updated Nov 9, 2026 |
| [Azure OpenAI data privacy](https://learn.microsoft.com/en-us/legal/cognitive-services/openai/data-privacy) | Updated June 5, 2026 |
| [Microsoft HIPAA offering](https://learn.microsoft.com/en-us/azure/compliance/offerings/offering-hipaa-us) | Updated Oct 10, 2024 |
| [AWS HIPAA-eligible services](https://aws.amazon.com/compliance/hipaa-eligible-services-reference/) | Updated Nov 16, 2026 |
| [gte-small model card](https://huggingface.co/Supabase/gte-small) | MIT |
| [Groq models and prices](https://console.groq.com/docs/models), [Groq billing FAQ](https://console.groq.com/docs/billing-faqs) | Checked Dec 2, 2026 |
| [Azure Retail Prices API](https://prices.azure.com/api/retail/prices) (Azure OpenAI and Azure Speech list prices, East US / East US 2) | Checked Dec 2, 2026 |
| [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) | Checked Dec 2, 2026 |
| [Supabase pricing](https://supabase.com/pricing) | Checked Dec 2, 2026 |

Not yet reviewed: Microsoft Product Terms, the full list of Azure services covered by Microsoft's BAA, Amazon Bedrock's data-use terms and US prices, and Supabase's HIPAA plan prices.
