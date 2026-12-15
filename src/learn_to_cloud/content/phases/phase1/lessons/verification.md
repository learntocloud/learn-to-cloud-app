You have practiced Linux navigation, text search, permissions, processes,
environment variables, Bash, archives, Terraform, and SSH. Now put all of
those skills to work on a live Linux server without step-by-step
handholding.

## Explain it back

Before you start, close the lessons. Write what you learned in this
phase from memory, in your own words. Then check it with the
[verify prompt](/prompts#verify). Fix each gap with the lessons, not with
AI.

## What to complete

1. Fork [learntocloud/linux-ctfs](https://github.com/learntocloud/linux-ctfs)
   into your signed-in GitHub account. Keep the fork public.
2. Follow the README instructions for your chosen cloud provider to deploy
   the CTF VM with Terraform and connect over SSH.
3. Solve all 18 challenges using the `verify` CLI on the VM.
4. Export your completion token using the exact GitHub username you signed
   in to Learn to Cloud with, then submit both requirements below.

## What verification checks

- **Fork requirement:** A public repository named `linux-ctfs` exists
  under your signed-in GitHub account and is a fork of
  `learntocloud/linux-ctfs`.
- **Token requirement:** The submitted completion token decodes cleanly,
  carries a valid signature, matches your signed-in GitHub username, and
  records all 18 challenges complete.

If token verification reports a username mismatch, re-run the export
command on the VM with your exact GitHub username. If the token fails to
decode, copy the entire base64 string again without missing the start or
end characters.

> [!NOTE]
> Automated verification checks only your GitHub fork and the signed
> completion token. It does not inspect your VM or your notes.

## Clean up your cloud resources

After both checks pass below, run `terraform destroy` in your local
`linux-ctfs` folder to delete the CTF VM and its supporting resources.
Confirm in your cloud console that no VM, disk, or public IP remains so
you avoid ongoing charges.
