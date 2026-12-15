"""Retired module and lesson slugs, kept so old phase links redirect."""

RETIRED_MODULE_SLUGS: dict[int, frozenset[str]] = {
    0: frozenset(
        {
            "prepare-to-learn",
            "linux",
            "networking",
            "programming",
            "cloud-computing",
            "devops",
            "cloud-engineer",
        }
    ),
    1: frozenset(
        {"developer-setup", "cloud-cli", "iac", "ssh", "cli-basics", "ctf-lab"}
    ),
    2: frozenset({"fundamentals", "protocols", "http", "troubleshooting-lab"}),
    3: frozenset({"python", "fastapi", "databases", "genai-apis", "build-the-app"}),
    4: frozenset(
        {
            "vms-compute",
            "security-iam",
            "cloud-networking",
            "database-deployment",
            "cloud-ai-services",
            "capstone",
        }
    ),
    5: frozenset(
        {
            "containers",
            "cicd",
            "infrastructure-as-code",
            "container-orchestration",
            "monitoring-observability",
            "ai-tooling-mcp",
            "capstone",
        }
    ),
    6: frozenset(
        {"iam-secrets", "network-security", "monitoring-incident-response", "capstone"}
    ),
    7: frozenset(
        {
            "you-are-not-unique",
            "resume-and-applications",
            "interview-prep",
            "networking",
            "job-search-capstone",
        }
    ),
}


# Merged or renamed lessons, mapped to the lesson that replaced them.
RETIRED_LESSON_SLUGS: dict[int, dict[str, str]] = {
    1: {
        "getting-started-with-the-basics": "practice-terminal-usage",
        "install-git": "practice-git-fundamentals",
        "what-is-terraform": "what-is-iac",
        "terraform-init": "practice-terraform",
        "terraform-apply": "practice-terraform",
        "practice-git-workflow": "practice-git-fundamentals",
        "set-up-github-copilot": "set-up-an-ai-assistant",
    },
    2: {
        "cloud-security-groups": "how-firewalls-work",
        "view-active-connections": "testing-network-connectivity",
    },
    6: {
        "application-access-and-identity": "threat-modeling-and-iam",
        "network-flow-logs": "private-networks-and-firewalls",
        "security-alerts": "audit-logging-and-threat-detection",
    },
    7: {
        "write-your-introduction": "write-your-uniqueness-statement",
        "tell-your-project-story": "prepare-your-stories",
        "talk-about-the-tech": "explain-your-technical-work",
    },
}


def is_retired_module_slug(phase_order: int, slug: str) -> bool:
    return slug in RETIRED_MODULE_SLUGS.get(phase_order, frozenset())


def replacement_lesson_slug(phase_order: int, slug: str) -> str | None:
    return RETIRED_LESSON_SLUGS.get(phase_order, {}).get(slug)
