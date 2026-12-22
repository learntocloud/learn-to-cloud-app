We have a bit of a problem with the way we tested the parcel API.
You know that package `101` returned `in transit` because you saw
it in your terminal. The next person who changes the route has to
know to try `101`. They also have to know what the answer should be.

That is a lot to leave up to memory for an app with two routes.

## Test the changes together

In Phase 2, you used `pytest` to write down what you expected the
app to do. We can do the same thing for package `101`. Now we have
to remember to run the test.

With **continuous integration (CI)**, you merge small changes into
a shared branch often. You set up automated checks so everyone gets
the same feedback, even if they forget to run `pytest` locally.

Run the checks on each pull request. Run them again after the merge.
The code on `main` can change while your pull request is open.

## What does CD stand for?

It depends on who decides when to release the change.

```text
Continuous delivery
Test -> Build -> Publish image -> Wait for approval -> Deploy

Continuous deployment
Test -> Build -> Publish image -> Deploy
```

With **continuous delivery**, you keep a tested version ready to release.
You can wait until the warehouse closes before you approve the release.
With **continuous deployment**, the release starts as soon as the checks
pass. Both approaches need a way to tell if the release worked.

## Follow one change

Suppose the latest commit on `main` starts with `abc123`. Which of
these tells you that customers see the new delivery date?

| Evidence | What you know |
| --- | --- |
| The tests passed. | The code passed the checks you wrote. |
| The registry has an image tagged `abc123`. | Someone published an image with that tag. |
| The deployment finished. | The deployment steps reported success. |
| The public API reports the new commit and returns a delivery date. | Your request reached the new code and the feature worked for that request. |

In a real release, record the full Git commit ID and the image digest.
The commit identifies the source. The digest identifies the image you
released. Two builds of the same commit can use different base images.

## Find this in the Journal Starter

Open `.github/workflows/ci.yml` in your fork. Find the events under
`on`. Which checks run on a pull request? Which run on a push to
`main`? Find the step that prepares PostgreSQL before the tests run.

Now look for the step that updates your running Journal API. If you
have never added one, you will not find it. That explains how you
can have a passing workflow and still be running last week's code.

## Go deeper

- [Continuous integration, delivery, and deployment](https://www.jetbrains.com/teamcity/ci-cd-guide/continuous-integration-vs-delivery-vs-deployment/)
