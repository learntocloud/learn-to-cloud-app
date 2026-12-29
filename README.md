<div align="center">

# Learn to Cloud

**Information is now abundant. Understanding is not.**

A free, open, and living cloud engineering curriculum.

[Start learning](https://learntocloud.guide) ·
[FAQ](https://learntocloud.guide/faq) ·
[Sponsor](https://github.com/sponsors/madebygps)

</div>

<img src="src/learn_to_cloud/static/img/first-web-server.webp" width="100%" alt="The NeXT computer that ran the first web server at CERN, with a handwritten label that reads: This machine is a server. Do not power it down." />

<sub>CERN, 1990. The first web server. Photo: Coolcaesar,
[CC BY-SA 3.0](https://commons.wikimedia.org/wiki/File:First_Web_Server.jpg).
Grayscale and cropped.</sub>

## About

[Learn to Cloud](https://learntocloud.guide) is a guide to deeply learning the
fundamentals of cloud engineering. It needs no prior cloud experience. This
repository holds both the curriculum and the web app that teaches it.

The curriculum has seven phases:

0. Linux and Bash
1. Networking Fundamentals
2. Programming Fundamentals
3. Cloud Platform Fundamentals
4. DevOps Fundamentals
5. Securing Your Cloud Applications
6. Interview & Job Prep

The app adds:

- In-app lessons, with AI prompts that help you check your understanding, not
  do the work for you
- Hands-on projects that are verified automatically against your GitHub
  repositories and deployed apps
- Progress tracking after you sign in with GitHub
- A public [analytics](https://learntocloud.guide/analytics) page

## Contributing

Contributions are welcome. Each pull request is reviewed for clarity, accuracy,
and consistency. Report problems in Issues and ask questions in Discussions.
Report security vulnerabilities privately; see [SECURITY.md](SECURITY.md).

### Quick start

You need Linux or WSL 2, Git, [uv](https://docs.astral.sh/uv/), and Podman.

```bash
bash scripts/setup.sh   # dependencies, PostgreSQL, migrations
uv run poe dev          # http://127.0.0.1:8000
uv run poe check        # run before you open a pull request
```

### Documentation

| Doc | Read it before you |
|-----|--------------------|
| [Development](docs/development.md) | Set up, run, or test the app locally |
| [Curriculum](docs/curriculum.md) | Write or change lessons, prompts, or diagrams |
| [Architecture](docs/architecture.md) | Change package boundaries or verification |
| [Database migrations](docs/migrations.md) | Change the schema |
| [Telemetry](docs/telemetry.md) | Change logs, metrics, or alerts |
| [Maintainer guide](docs/maintainer-guide.md) | Deploy, or work with Azure or Terraform |
| [Alert runbook](docs/runbooks/alerts.md) | Respond to a production alert |

### Built with Copilot

This repository is set up for GitHub Copilot. It has
[custom instructions](.github/copilot-instructions.md), a
[dog-food agent](.github/agents/dog-food.agent.md) that uses the app like a
learner, and [skills](.github/skills) for authoring diagrams, checking
production, and shipping changes.

### Tech stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.13, FastAPI, SQLAlchemy (async), PostgreSQL |
| Frontend | Jinja2, HTMX, Alpine.js, Tailwind CSS v4 |
| Auth | GitHub OAuth (Authlib), sessions stored in PostgreSQL |
| Infrastructure | Azure Container Apps, Azure Database for PostgreSQL, Terraform |
| CI/CD | GitHub Actions |

## License

MIT. See [LICENSE](LICENSE). You can reuse, adapt, and share the content freely.
