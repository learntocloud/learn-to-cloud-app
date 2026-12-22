Put your troubleshooting sequence (DNS, routes, firewalls, ports, and
HTTP) to work on broken cloud networks.

## Explain it back

Before you start, close the lessons. Write what you learned in this
phase from memory, in your own words. Then check it with the
[verify prompt](/prompts#verify). Fix each gap with the lessons, not with
AI.

## What to complete

1. Fork the [Networking Lab repository](https://github.com/learntocloud/networking-lab)
   into your GitHub account. Keep your fork public.
2. Follow the repository README to deploy the lab for your chosen cloud
   provider (AWS, Azure, or Google Cloud).
3. Diagnose and fix all four broken network incidents using `dig`,
   `ip route`, `nc`, `ss`, and `curl`.
4. Generate your completion token using the exact GitHub username you
   are signed in with here.
5. Submit both your fork URL and your completion token below.

## What verification checks

Verification runs two automated checks:

- **Networking Lab Fork.** Confirms that your signed-in GitHub account
  owns a public fork of `learntocloud/networking-lab`.
- **Networking Lab Completion Token.** Verifies the cryptographic
  signature on your token, confirms it came from the AWS, Azure, or
  Google Cloud networking lab, matches your signed-in GitHub username,
  and confirms that all four incidents are complete.

If token verification fails, check these three things first:

- Copy the entire token string with no extra spaces or line breaks.
- Confirm the GitHub username embedded in the token matches your
  signed-in GitHub username (case does not matter, spelling does).
- Confirm you pasted the Networking Lab token, not your Phase 0 Linux
  CTF token.

## Clean up your cloud resources

> [!WARNING]
> Cloud networking resources such as VMs, NAT gateways, load balancers,
> and public IP addresses bill while they stay deployed.

After verification passes, follow the lab README to destroy your
deployed resources (for example, `terraform destroy`). Open your cloud
console and confirm that no lab resources remain running.
