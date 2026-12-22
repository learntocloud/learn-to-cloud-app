Every phase in Learn to Cloud verifies work in your GitHub account. This
phase has two projects: a public GitHub profile repository that gets your
account ready, and a Linux Capture The Flag lab that proves your skills.

## Start with your profile README

1. Create a public repository whose name matches your GitHub username
   exactly (for example, `yourname/yourname`).
2. Initialize it with a `README.md` file.
3. Add a short introduction to `README.md`, including what you want to
   learn and which cloud provider you chose.

If you have not created a profile README before, follow GitHub's guide:
[Managing your profile README](https://docs.github.com/account-and-profile/how-tos/profile-customization/managing-your-profile-readme).

Use the same GitHub account for all Learn to Cloud verification steps.
Verification checks that a public repository matching your signed-in
GitHub username exists under your account. It does not read or grade
your `README.md` content. If verification says it cannot access the
repository, check that the repository is **Public** and that its name
matches your GitHub username exactly. If you recently renamed your
GitHub account, sign out of Learn to Cloud, sign back in, and resubmit.

## Then tackle the Linux CTF lab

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

1. Finish the profile README above and submit it.
2. Fork [learntocloud/linux-ctfs](https://github.com/learntocloud/linux-ctfs)
   into your signed-in GitHub account. Keep the fork public.
3. Follow the README instructions for your chosen cloud provider to deploy
   the CTF VM with Terraform and connect over SSH.
4. Solve all 18 challenges using the `verify` CLI on the VM.
5. Export your completion token using the exact GitHub username you signed
   in to Learn to Cloud with, then submit the remaining requirements
   below.

## What verification checks

- **Profile requirement:** A public repository matching your signed-in
  GitHub username exists under your account.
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
> Automated verification checks only your profile repository, your GitHub
> fork, and the signed completion token. It does not inspect your VM or
> your notes.

## Clean up your cloud resources

After both checks pass below, run `terraform destroy` in your local
`linux-ctfs` folder to delete the CTF VM and its supporting resources.
Confirm in your cloud console that no VM, disk, or public IP remains so
you avoid ongoing charges.
