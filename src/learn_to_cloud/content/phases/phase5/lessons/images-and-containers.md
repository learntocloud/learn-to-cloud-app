Think back to the first time you opened the Journal Starter in VS Code.
You opened the Dev Container and Python was already there. So was `uv`.
You could get right to work on the API.

That was a decision someone made for you. Now you get to make a similar
decision for the person who has to run your app. What do they actually
need?

## What goes into an image?

I like to start with the command I use to run the app. For our FastAPI
app, Uvicorn needs to import the Python code. That gives us a pretty
short list: Python, the packages the app uses, the code itself, and
the command to start Uvicorn.

We can put all of that in a Docker **image**. Git and the test suite
were useful while we wrote the app. Uvicorn has no use for either.

A **container** is an instance of an image. Start two containers from
one image and you get two separate processes. Each gets its own writable
layer on top of the same read-only image.

```text
Container A                     Container B
Uvicorn process                 Uvicorn process
Writable files for A            Writable files for B
         |                              |
         +------- Same image -----------+
             App code and packages
             Python and Linux files
```

What happens if A writes an entry to a file? B cannot see it. Stop A
and start it again, and the file is still there. Remove A and that
writable layer goes away. This is one reason your Journal API stores
entries in PostgreSQL outside the API container.

## How is this different from a VM?

In Phase 4, you chose an operating system when you created a VM. Each
VM boots its own kernel. Linux containers share the kernel of the Linux
machine that runs them. On a Mac, Docker Desktop runs a Linux VM for you.

You still need to pay attention to the processor. An image you build on
an Arm laptop might not run on an x86 cloud VM. Docker calls those two
platforms `linux/arm64` and `linux/amd64`.

## See the difference

Start Docker. Open a terminal on your computer, outside the Dev Container.
On Windows, use Ubuntu on WSL with Docker Desktop integration enabled.

```bash
docker run --rm python:3.14-slim python --version
docker image ls python
docker ps -a --filter ancestor=python:3.14-slim
```

Docker downloads the image if you do not have it. Python prints its
version and exits. `--rm` removes that container. The image stays on
your computer. Run the first command again. Docker can reuse the image.

There is a reason we ran `python --version` instead of a web server.
Python had one thing to do. It printed the version and exited. Docker
did exactly what we asked it to do, even though `docker ps` has
nothing to show us now.

## Go deeper

- [What is containerization?](https://github.com/resources/articles/containerization)
- [Containerization vs. virtualization](https://kodekloud.com/blog/virtualization-vs-containerization/)
- [What is Docker?](https://youtu.be/3c-iBn73dDE)
