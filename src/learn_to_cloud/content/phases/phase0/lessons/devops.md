You now have a cloud account and a rough map of Linux, networking, and
Python. Now suppose your team fixes a bug in a live cloud app. Who tests
the fix, who deploys it, and who notices if it slows down production?

**DevOps** is a way for software developers and operations engineers to
share that work instead of tossing code over a wall. Tools and
automation support the habit, but buying a tool alone does not create a
DevOps practice.

## Follow a change

Watch what happens when a team ships one change to a cloud-hosted
journal app:

1. A developer commits the change to **version control**, a shared file
   history that lets teammates review changes and roll back mistakes.
2. An automated **continuous integration (CI)** pipeline builds the code
   and runs tests. **Continuous delivery** keeps every passing build
   ready to release; **continuous deployment** releases it automatically
   once checks pass.
3. The team defines cloud resources in **infrastructure as code (IaC)**
   files instead of clicking through console menus, so environments stay
   repeatable.
4. The app runs in a **container**, a package holding the app and its
   dependencies. **Kubernetes** can run containers across multiple
   machines and replace failed ones.
5. After release, the team relies on **observability** to inspect the
   live app: **metrics** track measurements over time, **logs** record
   events, and **traces** follow one request across components.

No team needs every tool on day one. A small service with one database
often does better without Kubernetes. People still review changes,
investigate outages, and decide what to simplify.

## Why it helps

Small, reviewed changes and automated tests catch bugs before users see
them. Repeatable deployments cut down manual mistakes. Observability
turns a vague report like "the site feels slow" into specific timings
and error logs. No workflow prevents every outage, so fast diagnosis
matters as much as prevention.

You will practice each of these stages yourself in Phase 5. First, look
at how all of these skills fit together in a cloud engineer's day-to-day
role.

## Go deeper

These resources are optional:

- [What is Infrastructure as Code?](https://www.hashicorp.com/resources/what-is-infrastructure-as-code)
- [What is Kubernetes?](https://kubernetes.io/docs/concepts/overview/)
