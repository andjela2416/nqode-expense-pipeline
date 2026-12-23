# Expense claim pipeline

A command-line pipeline that reads employee expense claims and the PDF documents attached to them. For every claim it writes a category, the amount in EUR, a decision (`APPROVED`, `REJECTED` or `MANUAL_REVIEW`) and a short explanation.

An AI model reads the documents and reports facts. The decision comes from rules in code, so the same facts always lead to the same decision.

## How to run it

You need Python 3.12 or newer. Run all commands from the root folder of the repository.

### 1. Install the dependencies

Windows:

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

macOS or Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Create the environment file

1. Create a free API key at https://aistudio.google.com/api-keys.
2. Copy `.env.example` to `.env`.
3. Enter the key in `.env`.

| Variable     | Required | Meaning                                                                                     |
| ------------ | -------- | ------------------------------------------------------------------------------------------- |
| `AI_API_KEY` | yes      | Your Gemini API key                                                                         |
| `AI_MODEL`   | no       | One of the models in `pipeline/settings/models.py`. The default is `gemini-3.5-flash-lite`. |

Git ignores `.env`, so the key never gets into the repository.

### 3. Start the pipeline

```
python -m pipeline
```

The pipeline asks for three paths. Press Enter to accept the default.

| Question         | Default       | Meaning                           |
| ---------------- | ------------- | --------------------------------- |
| Claims CSV file  | `claims.csv`  | The list of claims                |
| Documents folder | `documents`   | The folder with the PDF documents |
| Results CSV file | `results.csv` | Where the results are saved       |

One run over the 40 claims takes about three minutes and 35 requests.

## Which AI model it uses and why

The pipeline uses Google Gemini, model `gemini-3.5-flash-lite`:

- It reads PDF files directly, with their layout, so the pipeline does not depend on text extracted from them.
- It returns JSON that follows a fixed schema.
- Its free tier allows about 500 requests per day, enough for many runs. The larger Flash models allow about 20, which is less than one run needs.

The assignment suggests the alias `gemini-flash-lite-latest`. I use a fixed model instead, because Google can point the alias to another model at any time and change the results. The alias is also missing from the stable `v1` API that the current SDK uses.

## How it arrives at its results

1. **Loading.** The pipeline reads the claims, the documents and the expense policy.
2. **Static checks.** Claims that need no AI decision go straight to `MANUAL_REVIEW`: credit notes, documents submitted more than once and documents that cannot be opened. Duplicates are found by content, because the same receipt can have a different file name. One shared request then adds the category and the total for these claims.
3. **Queue.** All other claims are sent to the AI one by one. A claim that fails goes back to the end of the queue and is tried again, at most 3 times.
4. **Prompt.** Every request contains the latest version of the instructions, the expense policy, the claim description and the PDF. The claimed amount is left out on purpose, so that the model reads the total from the document instead of repeating the claim.
5. **Answer.** The answer is checked against the schema. An invalid answer is requested again.
6. **Rules.** Code applies the policy to the facts from the answer and makes the decision.
7. **Results.** Every result is shown and saved immediately. If a run is interrupted, the next one continues where it stopped.

| The AI reports                                                 | Code determines                                 |
| -------------------------------------------------------------- | ----------------------------------------------- |
| Line items, amounts and the category of each item              | The category with the largest total             |
| Alcohol and personal items                                     | Whether the claimed amount matches the document |
| Client name, number of nights, type of transport               | Whether the limits are respected                |
| Whether the business purpose is clear and the description fits | Duplicates, credit notes and the final decision |

### Decision rules

| Situation                                                                                   | Decision                        |
| ------------------------------------------------------------------------------------------- | ------------------------------- |
| The claimed amount differs from the document                                                | `REJECTED`                      |
| The document contains alcohol or personal items                                             | `REJECTED`                      |
| A meal over 30 EUR, or over 80 EUR with a named client                                      | `REJECTED`                      |
| A room over 120 EUR per night                                                               | `REJECTED`                      |
| Equipment, software, services and other items over 200 EUR in total                         | `MANUAL_REVIEW`                 |
| The business purpose is not clear, or the document does not fit the description             | `MANUAL_REVIEW`                 |
| The same document in more than one claim                                                    | `MANUAL_REVIEW` for all of them |
| A credit note                                                                               | `MANUAL_REVIEW`                 |
| A document that cannot be read, is not in EUR, or has items that do not add up to the total | `MANUAL_REVIEW`                 |
| Everything else                                                                             | `APPROVED`                      |

If several rules apply, `REJECTED` is stronger than `MANUAL_REVIEW`.

### Assumptions

The policy does not define every case. I followed one principle: what the document proves wrong is rejected, and what is unclear goes to a person.

- Limits apply to each category inside a document. A hotel invoice with a room, a dinner and parking is checked as a room and a meal, not as one amount.
- The policy sets no limit for the category `other`, so it shares the 200 EUR limit.
- Public transport needs no stated purpose, but its amount still has to match the document.
- `amount_eur` is the amount on the document, not the claimed amount.

The limits are in `pipeline/policy/expense_policy.toml`. The prompt and the rules both read them from there.

## Rate limits and errors

Every attempt, including a failed one, is saved in a local log, `.state/request_log.jsonl`, together with the prompt version, the token counts and the answer. The pipeline uses this log to respect both limits:

- **Per minute:** the pipeline uses only 80% of the limit, 12 of the 15 requests, because the limits are approximate. When that pace is reached, it waits until the next request is allowed.
- **Per day:** when the limit is used up, the pipeline stops before it sends anything.

The limits of each model are in `pipeline/settings/models.py`, and the time when Google resets the daily limit is in `pipeline/settings/quota_reset.py`. Google does not publish the free limits for these models, so the numbers come from the assignment.

| Problem                                          | What happens                                                                                                                                     |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| HTTP 429, 5xx, timeout or no network             | Waits longer after each attempt and tries up to 5 times. If the service still does not answer, the claim goes back to the end of the queue. After 3 such claims in a row the pipeline stops, so that the daily limit is not wasted, and the next run continues from there. |
| Invalid answer, or a document that keeps failing | Asks again up to 5 times. If it still fails, the claim goes back to the end of the queue and is tried again, at most 3 times. Then it is marked `MANUAL_REVIEW` and the pipeline continues.                                                                          |
| Unexpected error in one claim                    | Handled like a document that keeps failing, so one claim cannot stop the run |
| Wrong API key or model                           | Stops immediately with an explanation                                                                                                            |
| Missing or damaged PDF                           | `MANUAL_REVIEW`, and the pipeline continues                                                                                                      |
| Invalid claims file                              | Stops before the first request and names the line                                                                                                |

## Project structure

```
pipeline/
  runner.py          order of the steps
  settings/          paths, environment, models and their limits, quota reset time
  domain/            claim, document, AI answer, result
  inputs/            path questions, loading of claims and documents
  static_checks/     duplicates, credit notes, unreadable documents
  rate_limiting/     request log, limit per minute, limit per day
  prompts/           versioned instructions and the prompt builder
  ai/                Gemini client, retries, error handling
  policy/            expense policy and decision rules
  stages/            static stage, queue, AI stage, resume
  outputs/           console and results file
tests/
```

To change a prompt, add a new file such as `v2.md` next to `v1.md` in `pipeline/prompts/instructions/`. The newest version is used automatically, and the log records which version produced each answer.

To run the tests:

```
pip install -r requirements-dev.txt
python -m pytest
```

## What I would improve with more time, and in case we have more load or this pipeline evolves into a more complex tool

- **More AI providers.** The pipeline already reads the model from `.env`, checks it against the list of supported models and stops at the start if the model is not on the list. For now the list contains only Gemini models. Instead of writing a client for each provider, I would send all requests through a gateway such as LiteLLM. It gives one interface to many providers and shows the spend, requests and tokens of each model in one dashboard. A model would qualify only if it can read PDF files and return JSON that follows a schema. The code that knows about Gemini is in the `ai` and `settings` folders, so the rules, the queue and the results file would not change.
- **A model for each step.** The list of models could also define which model each step uses: a cheaper one for simple classification, and a stronger one only for claims with an unclear purpose. The evaluation suite described below would show whether the difference in accuracy justifies the cost.
- **Tracing.** The local request log is enough while there is one AI call per claim. If the pipeline grew to more steps, I would record every claim as a trace in a service such as Langfuse, with the duration, tokens and cost of each step. That would show where time and money are spent. Langfuse also manages prompt versions and runs experiments on datasets, so the evaluation suite could be built on it. Receipts contain business data, so I would host the service myself and mask sensitive fields.
- **Reusing answers.** The request log already stores every answer. I would add a fingerprint of the whole input to each record: the instructions, the claim, the document and the model. When the same input comes again, the pipeline would reuse the saved answer, so a repeated run would cost no requests.
- **Statistics from the log.** The same log is the raw data for statistics: tokens and duration per claim, the share of failed requests, and how often an answer changes between runs. I would also save the final decision of every run there, so that decisions can be compared over time.
- **Parallel requests.** On the free tier the limit of 15 requests per minute sets the pace, so they would help little. On a paid tier they would shorten the run.
- **Links between claims.** A credit note could be matched with the original purchase. Two scans of the same receipt could be found by vendor, number and date.
- **Exchange rates** for documents that are not in EUR.
- **A review screen** where a manager sees the document next to the explanation and confirms or changes the decision.

## Protecting the pipeline from regressions

A small change to the prompt, or a new model, can change decisions without causing any error. I would check changes on three levels:

1. **Rules without AI.** Unit tests cover every limit and rule. They take about a second and would run on every commit.
2. **Recorded answers.** The request log already stores AI answers. Replaying them through the rules shows whether a change in code alters any decision, without a single request.
3. **An evaluation suite for prompts and models.** It runs the pipeline on claims with known answers and compares versions with each other.

### Evaluation suite

- **Dataset.** It contains claims for which people have agreed on the correct category, amount and decision, including the difficult ones: a hotel invoice with dinner, a pub receipt without alcohol, a taxi at night, amounts exactly at a limit. Corrections made by reviewers would become new examples. Part of the dataset would be used only for the final check, so that the prompt is not tuned to the examples it is tested on.
- **Runs.** Every combination of model and prompt version runs on the whole dataset several times, because answers can vary. Different models can run in parallel, since each model has its own rate limits. The larger models would need a paid tier, because the free one allows only about 20 requests per day.
- **Saved results.** Every run is saved with its model, prompt version and date, so that any two runs can be compared later. The request log already records the model, prompt version, duration, token counts and answer of every request.
- **Comparison.** One report shows all combinations side by side:

| Measure | What it shows |
|---|---|
| Accuracy | The share of correct categories, amounts and decisions. Wrongly approved claims are counted separately, because they are the most expensive mistake. |
| Cost | The price of all tokens per 100 claims |
| Latency | The median and the slowest answer time |

A new version would be accepted only if no claim becomes wrongly `APPROVED` and accuracy does not drop. Among the versions that pass, cost and latency would decide.

As a starting point for such a comparison, the run in `results.csv` used about 65,000 input and 9,000 output tokens, with a median answer time of 1.7 seconds.

Repeated runs matter in practice. During development, claim 27 ("Contract translation for a client") was approved in one run and sent to review in the next, because the model once expected the client's name. The instructions now say that missing details do not make the purpose unclear, and the claim was then approved in five out of five attempts.

### Prompt playground

For work on the prompt, I would add a small tool on top of the same suite. It would let me edit the instructions, run them on a small sample and immediately see which decisions changed compared with the current version. A version that looks better there would still have to pass the full evaluation before it is used.
