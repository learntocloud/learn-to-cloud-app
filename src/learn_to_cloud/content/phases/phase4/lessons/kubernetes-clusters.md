Remember `north` and `south`? We ran two copies of the parcel API
on one computer. When we stopped `north`, `south` kept running.
For that exercise, two `docker run` commands worked just fine.

Now suppose we need to keep two copies running across ten machines.
One of the machines goes down at 2 a.m. Someone has to notice,
find another machine with room, and start a replacement.

That is the part of the job I would rather give to Kubernetes.

## Who does what in a cluster?

A Kubernetes **cluster** has a control plane and worker machines
called **nodes**. The control plane decides where to run your app.
The nodes run it.

```text
kubectl -> Kubernetes API
                |
          Control plane
           /         \
          v           v
       Node 1       Node 2
        Pod A        Pod B
```

You send a request to the API with `kubectl`. The **scheduler** picks
a node for each new Pod. An agent on that node, the **kubelet**, works
with the container runtime to start the containers.

## What is a Pod?

A **Pod** is the smallest unit Kubernetes schedules. A Pod can run
several containers. They share a network address. Two containers in
the same Pod cannot both listen on the same address and port.

For the parcel API, put one container in each Pod. Each Pod gets
its own IP address. Both copies can listen on port `8000`.

## Describe the result you want

You want two copies of the API. Write that number in a **Deployment**.
Kubernetes controllers compare the number you requested with the
number of Pods that exist. If one Pod disappears, a controller
creates a replacement. This process is called **reconciliation**.

The replacement can have a new IP address. The app that calls your
API needs a stable address. You will give it one with a **Service**.

## What happens if the node goes down?

Look at the diagram again. It has two nodes. The cluster we are
about to create on your computer has one.

We can delete a Pod and watch Kubernetes replace it. But if we
shut down the only node, where would the replacement go?

Two replicas are useful for practicing a rollout. They still
depend on the same machine.

## Go deeper

- [Kubernetes overview](https://kubernetes.io/docs/concepts/overview/)
- [Kubernetes components](https://kubernetes.io/docs/concepts/overview/components/)
