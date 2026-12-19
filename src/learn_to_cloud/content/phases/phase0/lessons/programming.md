Checking one server by hand in a terminal takes seconds. Checking twenty
servers every morning by hand is slow and easy to get wrong. A
**program** is a set of instructions a computer runs the same way every
time.

## Install Python

Python is the language you will use for automation and backend services
in later phases. Install it on your computer:

- **Windows:** Download the installer from
  [python.org/downloads](https://www.python.org/downloads/). On the first
  screen, select **Add python.exe to PATH**. Then select **Install Now**.
- **macOS:** Download the installer from
  [python.org/downloads](https://www.python.org/downloads/) and run it.
- **Linux:** Most distributions include Python. If yours does not,
  install it with your package manager. On Ubuntu or Debian, run
  `sudo apt install python3`.

Open a new terminal and check the version:

```bash
python3 --version
```

On Windows, use `python --version` or `py --version`. You should see a
version number such as `Python 3.14.2`. If the terminal reports that the
command is not found, close the terminal, open a new one, and try again.
On Windows, confirm you checked **Add python.exe to PATH**.

## Try Python interactively

Start the Python prompt with `python3` (or `python` on Windows). Wait
for the `>>>` prompt. Type each line below without the `>>>` prefix and
press Enter:

```python
2 + 3
"cloud" * 3
exit()
```

Python prints the result after each line:

```output
5
'cloudcloudcloud'
```

`exit()` returns you to your shell prompt.

## Read a small program

This example stores a service name and prints it:

```python
service = "journal-api"
print(service)
```

`service` is a **variable**: a name for a value. The text between quotes
is a **string**. `print` displays the value:

```output
journal-api
```

## Write your first script

A **script** is a program saved in a file so you can run it again.
Create a file named `services.py` in a practice folder and add this
code:

```python
services = ["journal-api", "auth-api", "billing-api"]
healthy = 2

print("Checking", len(services), "services")

for service in services:
    print("-", service)

if healthy < len(services):
    print("At least one service needs attention")
```

In your terminal, move to the folder that holds `services.py` and run:

```bash
python3 services.py
```

On Windows, run `python services.py`. You should see:

```output
Checking 3 services
- journal-api
- auth-api
- billing-api
At least one service needs attention
```

`services` is a **list**: one name holding multiple values. `len` counts
the items. The `for` loop runs its indented line once per item. The `if`
statement runs its indented line only when the condition is true. Python
groups code by indentation, so keep the four-space indents intact. If
you see `IndentationError`, check the leading spaces on that line.

Change `healthy` to `3`, save the file, and run it again. The warning
line disappears because `3 < 3` is false.

## Read JSON

Cloud services exchange data through an **API**, an interface that lets
one program request data from another. Most cloud APIs return **JSON**,
a text format built from named values:

```json
{"service": "journal-api", "healthy": true, "requests": 128}
```

This object has three fields: `service` (text), `healthy` (true or
false), and `requests` (a number).

Save this script as `read_service.py`:

```python
import json

response = '{"service": "journal-api", "healthy": true, "requests": 128}'
data = json.loads(response)

print(data["service"])
print(data["requests"])
```

Run it from the same folder:

```bash
python3 read_service.py
```

You should see:

```output
journal-api
128
```

`json.loads` turns JSON text into Python data, and square brackets read
a field by name. This script uses local sample text instead of calling a
live server. Change `128` to another number and run the script again to
verify the output updates. If Python raises `JSONDecodeError`, check for
missing quotes or a stray comma inside `response`.

## Why this matters in the cloud

Imagine checking ten cloud services every five minutes. A script can
parse each JSON response and flag the one service that stopped
answering. Automation saves time, but you still have to inspect what
your script assumes and verify its output. Next, you will look at where
those cloud services actually run.
