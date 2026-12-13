A program is a set of instructions a computer can follow. A programming
language gives people a way to write those instructions. A cloud engineer
can use a program to repeat a task, inspect results, or change resources
without performing every action by hand.

## Install Python

Python is a programming language used for automation. Install it on your
computer:

- **Windows:** Download the installer from
  [python.org/downloads](https://www.python.org/downloads/). On the first
  screen, select **Add python.exe to PATH**, then select **Install Now**.
- **macOS:** Download the installer from
  [python.org/downloads](https://www.python.org/downloads/) and run it.
- **Linux:** Most distributions include Python. If yours does not, install
  it with your package manager. On Ubuntu or Debian, run
  `sudo apt install python3`.

Open a new terminal and check the version:

```bash
python3 --version
```

On Windows, use `python --version` or `py --version`. The output shows a
version number, for example `Python 3.13.1`. If the terminal cannot find
the command, close it, open a new one, and try again.

## Try Python interactively

Start Python with `python3` (or `python` on Windows). The prompt changes to
`>>>`. Python runs each line when you press Enter:

```python
>>> 2 + 3
5
>>> "cloud" * 3
'cloudcloudcloud'
>>> exit()
```

`exit()` returns you to the terminal.

## Read a small program

This example stores a service name and prints it:

```python
service = "journal-api"
print(service)
```

`service` is a variable: a name for a value. The text between quotes is a
string. `print` displays the value. The output is:

```output
journal-api
```

## Write your first script

A script is a program saved in a file. Create a file named `services.py`
with any text editor and add this code:

```python
services = ["journal-api", "auth-api", "billing-api"]
healthy = 2

print("Checking", len(services), "services")

for service in services:
    print("-", service)

if healthy < len(services):
    print("At least one service needs attention")
```

In the terminal, go to the directory that has the file. Run it with
`python3 services.py` (or `python services.py` on Windows). The output is:

```output
Checking 3 services
- journal-api
- auth-api
- billing-api
At least one service needs attention
```

`services` is a list: one name for many values. `len` counts the items.
The `for` loop runs the indented line once for each item. The `if`
statement runs its indented line only when the condition is true. Python
uses indentation to group lines, so keep the spaces.

Change `healthy` to `3` and run the script again. The last line does not
appear, because the condition is now false.

## Read JSON

Cloud services often return data from an API, an interface that lets one
program request information from another. A common format for this data is
JSON. JSON represents an object as named values. Here is a small example:

```json
{"service": "journal-api", "healthy": true, "requests": 128}
```

The object has three names: `service`, `healthy`, and `requests`. Their
values are text, a true-or-false value, and a number.

Save the following as `read_service.py`:

```python
import json

response = '{"service": "journal-api", "healthy": true, "requests": 128}'
data = json.loads(response)

print(data["service"])
print(data["requests"])
```

Run it with your system's Python command, for example
`python read_service.py` or `python3 read_service.py`. The output is:

```output
journal-api
128
```

`json.loads` converts the JSON text into Python data. The square brackets
select values by name. This example uses local sample data; it does not
contact an API. Try changing the request count, then run the script again.
If you get an error, check the quotes, braces, and spelling.

## Connect programming to cloud work

Imagine checking the health of ten services. A script can read each
response and report which services need attention. Automation makes a
repeatable task easier to perform, but you still need to understand and
check what the program does.
