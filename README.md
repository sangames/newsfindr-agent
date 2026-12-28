# NewsFindr

An AI agent that turns a person's interests into a short news briefing: up to three recent items, each with its source, its date and the reason it was picked.

This began as coursework in the Post Graduate Program in AI and Machine Learning (Great Learning, University of Texas at Austin). I rebuilt the notebook as a package with tests, a demo page and a container.

## How it works

1. **Look up the reader.** Their interests come from a small SQLite database. The email address is only used for the lookup and never goes to the model or the search.
2. **Plan.** The language model suggests up to two search queries. The reader's own words are always searched first.
3. **Search.** News from the last 30 days, through DuckDuckGo. A result without a link, a title and a date is dropped.
4. **Screen.** The model picks items that answer the request, and says why.
5. **Summarise.** The model writes a short summary of each, from its title and snippet.

The order of the steps is fixed in code, so the model can't skip one or add one.

## What keeps it honest

- The model chooses items by number. A number that was never offered is dropped, so every link comes from the search and none from the model.
- Search results are untrusted text. The model is told to ignore instructions inside them, it has no tools to misuse, and the page shows its answers as plain text.
- If nothing qualifies, the briefing is empty. It isn't filled up with weak items.

## Run it

You need a Groq API key in `GROQ_API_KEY`.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[test]"
pytest                     # needs no key and no network
export GROQ_API_KEY=...
streamlit run app.py
```

`NEWSFINDR_MODEL` changes the model. The default is `openai/gpt-oss-120b`.

## Deploy it

- **Container:** `docker build -t newsfindr . && docker run -p 8501:8501 -e GROQ_API_KEY newsfindr`
- **Streamlit Community Cloud:** choose this repository and `app.py`, and add `GROQ_API_KEY` under Secrets.

Anyone who can open the page can use up your key's allowance, so set a spending limit or put it behind a login.

## Limits

- Summaries come from the headline and snippet, not the full article. Read the article before relying on one.
- Telling a model to ignore instructions in a headline lowers the risk of prompt injection. It doesn't remove it. The worst a bad headline can do here is get itself picked or described wrongly.
- The tests use a stand-in for the model. They check the steps around it, not the quality of its choices.
- The three readers in the database are made up.
