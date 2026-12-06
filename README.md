# SQLite Paper Stock Slack Check

Join synthetic paper stock to incoming and reserved quantities and report what remains available per stock code.

![Output from the bundled sample run](docs/demo.webp)

## Run

Use Python 3.11 or newer with its bundled SQLite.

```sh
python app.py sample.json
```

Enter opening sheets by stock ID and planned receive and reserve movements. The chosen window includes both endpoints. The query combines same-day movements and tracks availability at the end of each affected day. A later delivery can clear the final deficit while the first short day and minimum still show it.

Run `python check.py` with Python 3.11 or newer to verify the sample and invalid-input behavior.
