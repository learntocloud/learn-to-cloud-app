In Phase 3, you ran PostgreSQL in a container. You pulled the
`postgres:18` image, published a port, and kept the data in a named
volume. Someone else built that image. Now we build one for our own
app. What does the person who runs it actually need?

## What goes into an image?

I like to start with the command I use to run the app. For our FastAPI
app, Uvicorn needs to import the Python code. That gives us a pretty
short list: Python, the packages the app uses, the code itself, and
the command to start Uvicorn.

That is what goes in the **image**. Git and the test suite were useful
while we wrote the app. Uvicorn has no use for either.

Each container started from that image gets its own writable layer on
top of the same read-only image.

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
writable layer goes away. That is why you gave PostgreSQL a volume in
Phase 3. It is also why the Journal API stores entries in PostgreSQL
outside the API container.

## How is this different from a VM?

In Phase 4, you chose an operating system when you created a VM. Each
VM boots its own kernel. Linux containers share the kernel of the Linux
machine that runs them. On a Mac, Docker Desktop runs a Linux VM for you.

You still need to pay attention to the processor. An image you build on
an Arm laptop might not run on an x86 cloud VM. Docker calls those two
platforms `linux/arm64` and `linux/amd64`.

## Check the base image

Our Dockerfile will start from `python:3.14-slim`. Open a terminal on
your computer, outside the Dev Container. On Windows, use Ubuntu on WSL.

```bash
docker run --rm python:3.14-slim python --version
docker image inspect python:3.14-slim --format '{{.Os}}/{{.Architecture}}'
```

Python prints its version and exits. `--rm` removes the container, but
the image stays cached for the next lesson. The second command shows
the platform Docker pulled for your machine.

## Go deeper

- [What is containerization?](https://github.com/resources/articles/containerization)
- [Containerization vs. virtualization](https://kodekloud.com/blog/virtualization-vs-containerization/)
- [What is Docker?](https://youtu.be/3c-iBn73dDE)
