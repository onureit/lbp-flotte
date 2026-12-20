# Deploy to Streamlit Community Cloud

Live app: https://lbp-flotte-w53ej4nstrw2957gup3elv.streamlit.app

The app needs no API key and no secret. Outputs are computed when the app starts.

## First deployment

1. Put the repository on GitHub. From the project folder:

   ```
   gh repo create lbp-flotte --public --source . --push
   ```

   Without the GitHub CLI: create an empty repository on github.com, then

   ```
   git remote add origin https://github.com/<account>/lbp-flotte.git
   git push -u origin HEAD
   ```

2. Open [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub. The repository must be public, or Streamlit must be given access to private repositories.
3. Click **Create app**, then choose to deploy from GitHub.
4. Fill in the form:

   | Field | Value |
   | --- | --- |
   | Repository | `<account>/lbp-flotte` |
   | Branch | `master` |
   | Main file path | `app.py` |
   | App URL | `lbp-flotte` |
   | Advanced settings → Python version | 3.12 |

5. Click **Deploy**. The first start takes a few minutes.
6. In the app's sharing settings, allow anyone with the link to view it, so reviewers do not need an account.
7. Open the link on a computer and on a phone. The total owed must be **321 000 F**.

If the address `lbp-flotte` is taken, choose another one and update the first line of `README.md`.

## Update the app

Push to the same branch: `git push`. Streamlit redeploys by itself. A change to `requirements.txt` reinstalls the packages.

## Secrets

None today. When the live data sources are connected (see [live_data.md](live_data.md)), put their keys in the app's **Settings → Secrets**, never in the repository.

## What was checked

| Check | Result |
| --- | --- |
| Clean Python 3.12 environment, only `requirements.txt` installed | Installs |
| `python -m fleet.pipeline` in that environment, with no outputs present | Same outputs as the repository |
| Full test suite in that environment | Passes |
| `streamlit run app.py` in headless mode | Starts and serves the page |

The live app was opened in a browser without a Streamlit account: the five pages load and the total owed is 321 000 F. Uploads and saved decisions were not tried on the live app, because they would change what other visitors see.

Community Cloud supports every Python version that still gets security updates, uses 3.12 by default, and accepts `requirements.txt` in the repository root.
Sources: [Deploy your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).

## Limitation

In the hosted app, uploads and decisions are saved on the server's disk and are lost when the app restarts. They are also shared by everyone who opens the link. The reference results always come from the files in the repository.
