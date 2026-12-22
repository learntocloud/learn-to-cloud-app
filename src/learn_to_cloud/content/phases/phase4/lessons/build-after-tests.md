Look at the order of the steps in `checks`. It would make very
little sense to run `pytest` before we install the dependencies.
GitHub runs those steps in the order we wrote them.

Jobs work differently. You can put `package` at the very bottom of
the file and GitHub can still start it alongside `checks`. We need
to tell GitHub that the build depends on the tests. That is what
`needs` does.

## Add a second job

Open `~/parcel-api/.github/workflows/checks.yml`. Add this block at
the end. Line up `package` with `checks` under `jobs`.

```yaml
  package:
    needs: checks
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - name: Build the image
        run: docker build -t "parcel-api:$GITHUB_SHA" .
      - name: Check the app import
        run: docker run --rm "parcel-api:$GITHUB_SHA" /app/.venv/bin/python -c "from main import app"
```

`package` gets a new runner. That is why it checks out the code again.
The last step replaces the image's default command for one run. If you
forgot to copy `main.py`, the import fails even if the tests passed
on the first runner.

`GITHUB_SHA` identifies the commit for the event. For a pull request,
it usually identifies a test merge commit. On a push to `main`, it
identifies the commit that the push put at the tip of `main`.

## Watch a job skip

Create a practice branch:

```bash
cd ~/parcel-api
git switch -c check-package
```

In `test_main.py`, change the expected status from `in transit` to
`delivered`. Leave the app alone.

```bash
git add .github/workflows/checks.yml test_main.py
git commit -m "Check that a failed test stops the build"
git push -u origin check-package
```

Open a pull request into `main`. Open the run in **Actions**. Find
the assertion that failed. `package` should say **Skipped**.

This is the result we wanted. If `package` also failed, open its
logs. A build that ran and failed is a very different problem from
a build that never started.

Change the expected status back to `in transit`. Commit the fix.
Push it to the same branch. Wait for both jobs to pass. Merge the
pull request. Switch back to `main` locally. Run `git pull --ff-only`.

## Where did the image go?

When the runner goes away, its local image goes with it. A later job
needs a way to get that image. In a release workflow, sign in to the
registry after the tests pass. Push the image from the job that built
it. Deploy that same image instead of building it again.

Keep publishing separate from pull request checks. For example, this
condition limits a step to pushes to `main`:

```yaml
if: github.event_name == 'push' && github.ref == 'refs/heads/main'
```

Go back to the two runs on your pull request. All we changed
between them was the expected status in a test. That was enough
to decide whether GitHub built an image.
