# FX Monte Carlo Simulator

A web app that shows US companies how much their euro and rupee revenue could be worth in dollars, and how much hedging would reduce the risk.

**Live app:** (https://webmontecarlosim.onrender.com/)

Any MNC or multi-national company that earns euros or Indian rupees can't know how many dollars that revenue will bring in, because exchange rates keep moving. Instead of one number at today's rate, this app uses the monte carlo simualation technique to simulate possible futures and shows the full range. 

## Features

- **Risk summary:** the median outcome, likely range of values, 95% VaR, 95% CVaR and chance of a loss. 
- **Real market data:** Uses Frankfurther's API to fill in today's exchange rates and volatility and correlation from the last couple of years. 
- **Hedge comparison:** shows how the risk changes from 0% to 100% hedged
- **Saved simulations:** log in with Google to save, reopen and delete your own simulations
- **Shareable results:** Every Results Page has it's own link

## Setup

You need [Git](https://git-scm.com/) and [Anaconda](https://www.anaconda.com/download). Run these commands in a terminal.

**1. Download the code:**

```sh
git clone https://github.com/KashewV/WebMonteCarloSim.git
cd WebMonteCarloSim
```

**2. Create and activate a virtual environment:**

```sh
conda create -n fx-env python=3.10
conda activate fx-env
```

**3. Install the packages:**

```sh
python -m pip install -r requirements.txt
```

This is enough to run simulations but if you want the google setup (#google-setup-optional) below.

## Usage

### Web app

```sh
python -m flask --app web_app run --debug
```

Then open http://127.0.0.1:5000.

### Command line

The model also runs without the web app:

```sh
python app/simulate.py
python app/simulate.py --rev-eur 300000 --hedge-eur 0.5 --out results.csv
python app/simulate.py --help
```

Here, percentages are written as decimals, so `0.5` is 50%. The `--out` option saves every simulated outcome to a CSV file.

## Testing

```sh
python -m pytest
```

These are our tests, GitHub Actions runs them on every PR and whenever `main` changes. 

## Google setup (optional)

This is just for google setup

1. **Create a project** in the [Google Cloud Console](https://console.cloud.google.com) and enable the *Google Sheets API*.
2. **Create a login client** under *Google Auth Platform > Clients*, with the type Web application. Add these redirect addresses:
   - `http://127.0.0.1:5000/auth/google/callback`
   - `http://localhost:5000/auth/google/callback`
3. **Create a service account** under *IAM & Admin > Service Accounts*. Download a JSON key for it and save it in this folder as `google-credentials.json`.
4. **Create a blank Google Sheet** and share it with the service account's email as an Editor.
5. **Copy `.env.example` to a new file called `.env`** and fill it in:

   | Variable | Value |
   | --- | --- |
   | `SECRET_KEY` | A long random string that protects logins |
   | `GOOGLE_CLIENT_ID` | From the login client |
   | `GOOGLE_CLIENT_SECRET` | From the login client |
   | `GOOGLE_SHEETS_DOCUMENT_ID` | The part of the Sheet's URL between `/d/` and `/edit` |

6. **Add the column headers to the Sheet** :

   ```sh
   python -m app.models.saved_simulation
   ```


## Deploying to Render

Create a **Web Service** from this repository with these settings:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn "web_app:create_app()"`
- **Environment variables:** the four from the table above, plus:
  - `PYTHON_VERSION` = `3.10.14`
  - `GOOGLE_CREDENTIALS_FILEPATH` = `/etc/secrets/google-credentials.json`
- **Secret file:** `google-credentials.json`

Then add `https://YOUR-APP.onrender.com/auth/google/callback` to the login client's redirect addresses.



## How it works

1. **Market data:** daily European Central Bank rates come from the [Frankfurter API](https://frankfurter.dev). Volatility and correlation are measured from month-to-month changes.
2. **Simulation:** exchange rates follow geometric Brownian motion in monthly steps, with the euro and rupee correlated based on values.
3. **Hedging:** the hedged share of revenue is converted at a forward rate, calculated from today's rate and each country's interest rate. The rest uses the simulated rate.
4. **Results:** outcomes are compared with the value of the revenue at today's rates. The random "seed" is fixed, so the same inputs give the same results. 

**Limits:** the model assumes volatility stays constant, so sudden shocks like a crisis will lead to inaccurate results. But also who can predict crisis.

### Project structure

```
app/                  the model, market data and saved simulations
web_app/              the Flask app: routes, form inputs, templates and styles
test/                 automated tests
notebooks/            the investigation that tested the idea on real data
.github/workflows/    runs the tests on GitHub
```

## Credits

Built by Kash Vittala. The Google login and Google Sheets storage are adapted from Professor Rossetti's [flask-sheets-template-2024](https://github.com/prof-rossetti/flask-sheets-template-2024).
