# Basic commands

## venv (PowerShell)

```powershell
py -m venv .venv          # create
.venv\Scripts\Activate.ps1    # activate
deactivate                    # leave
```

If activation is blocked:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## .env

Library: `python-dotenv`

```powershell
pip install python-dotenv
```

`.env`:

```
API_KEY=abc123
```

Python:

```python
import os
from dotenv import load_dotenv

load_dotenv()  # reads .env into os.environ
api_key = os.getenv("API_KEY")
```
