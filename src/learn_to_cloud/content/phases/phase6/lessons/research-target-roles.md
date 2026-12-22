Search a job board for "cloud engineer" and you get thousands of
results. Many ask for five years of experience, three certifications,
and every tool you have ever heard of. It is easy to close the tab
and decide you are not ready.

Do not guess from one scary listing. Collect real ones and let the
pattern tell you what matters. That pattern will drive your resume,
your interview prep, and the gaps you close next.

## Collect 5 to 10 listings

Search for roles you would be genuinely excited to get. Entry-level
cloud work hides behind many titles, so try several:

- Cloud support engineer or cloud support associate
- Associate or junior cloud engineer
- Junior DevOps engineer
- Systems administrator with cloud duties
- IT support or help desk roles that mention a cloud provider

Do not filter yourself out over the title or the years of experience.
Early in your career, the goal is not the perfect move. It is one
step forward. If a role is a reasonable fit, it belongs on the list.

Save each listing as a plain text file. Copy the full description,
not just the requirements, because the responsibilities tell you what
the job actually looks like day to day.

```bash
mkdir -p ~/job-search/listings
```

Name each file so you can find it later, such as
`~/job-search/listings/01-contoso-cloud-support.txt`.

## Count the recurring skills

Reading ten listings in a row blurs together. A short script can
count how many listings mention each skill. You wrote Python like
this in Phase 2.

Save this as `~/job-search/count_skills.py`:

```python
import re
from collections import Counter
from pathlib import Path

SKILLS = {
    "Linux": ["linux", "bash"],
    "Python": ["python"],
    "Networking": ["networking", "dns", "tcp/ip", "subnet", "subnetting"],
    "Azure": ["azure"],
    "AWS": ["aws", "amazon web services"],
    "Google Cloud": ["gcp", "google cloud"],
    "Terraform": ["terraform"],
    "Docker": ["docker", "container", "containers"],
    "Kubernetes": ["kubernetes", "k8s", "aks", "eks", "gke"],
    "CI/CD": ["ci/cd", "github actions", "pipeline", "pipelines"],
    "Monitoring": ["monitoring", "prometheus", "grafana", "cloudwatch"],
    "IAM": ["iam", "least privilege"],
    "SQL": ["sql", "postgresql"],
}


def mentions(text: str, aliases: list[str]) -> bool:
    for alias in aliases:
        pattern = rf"(?<!\w){re.escape(alias)}(?!\w)"
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False


listings = sorted(Path("listings").glob("*.txt"))
if not listings:
    raise SystemExit("No listings found. Save some .txt files in listings/ first.")

counts = Counter()
for path in listings:
    text = path.read_text(encoding="utf-8")
    for skill, aliases in SKILLS.items():
        if mentions(text, aliases):
            counts[skill] += 1

print(f"Skills across {len(listings)} listings:\n")
for skill, count in counts.most_common():
    print(f"{count:>3}  {skill}")

missing = [skill for skill in SKILLS if skill not in counts]
if missing:
    print(f"\nNot mentioned: {', '.join(missing)}")
```

Run it from the `~/job-search` folder:

```bash
cd ~/job-search
uv run count_skills.py
```

Here is the output from a test run with four sample listings. Your
numbers will differ:

```output
Skills across 4 listings:

  3  Linux
  3  Python
  3  Networking
  3  Azure
  2  AWS
  2  Terraform
  2  Docker
  2  Kubernetes
  2  Monitoring
  1  CI/CD
  1  IAM
  1  SQL

Not mentioned: Google Cloud
```

Two choices in the script are worth knowing about.

It counts **listings**, not mentions. A listing that says "AWS" nine
times still counts once. You want to know how many employers care
about a skill, not how wordy one employer is.

It matches whole terms with `(?<!\w)` and `(?!\w)` instead of the
more common `\b`. A word boundary needs a letter or digit on one
side, so `\bc#\b` misses "C#" in a sentence like "I know C# well."
The lookarounds only check that no letter or digit touches the term,
which works for `ci/cd` and `c#` too.

## Read what the script missed

The script only finds the words you put in `SKILLS`. In the test run
above, the cloud support listing asked for PowerShell, Windows
Server, and ServiceNow. None of them appeared in the output, because
none of them were in the dictionary.

Skim your listings one more time for terms that repeat but are not
counted. Add them to `SKILLS` and run the script again. Certification
names like `AZ-104` and soft skills like "customer-facing" are common
misses.

Look at what the numbers tell you:

- Skills in most listings belong near the top of your resume, if you
  have them.
- Skills in many listings that you do not have yet are your gap list.
  You will close the biggest ones when you tailor your resume.
- Skills in only one listing can wait.

> [!WARNING]
> Fake job offers target people who are actively searching. An honest
> employer will never ask you to pay for training or equipment, send
> you a check and ask for part of it back, or ask for your Social
> Security number or bank details before you have interviewed and
> been hired. Find the job on the company's own careers page before
> you apply. Some fake recruiters also send a "take-home" repository
> and ask you to run it. Running it installs malware that steals
> browser passwords and cloud credentials. Never run a stranger's
> code on the machine that holds your cloud keys. Before you run
> anything, read `package.json` scripts, `.vscode/tasks.json`, and
> any Git hooks. If you still need to run it, use a disposable
> virtual machine with no saved credentials.

Pick two or three listings you would most like to land. Copy them to
`~/job-search/listings/favorites/`. You will write introduction
variants for them, tailor your resume to them, and rehearse against
them.

## Go deeper

- [Job scams (FTC)](https://consumer.ftc.gov/articles/job-scams)
- [Contagious Interview: Malware delivered through fake developer job interviews (Microsoft Security)](https://www.microsoft.com/en-us/security/blog/2026/03/11/contagious-interview-malware-delivered-through-fake-developer-job-interviews)
