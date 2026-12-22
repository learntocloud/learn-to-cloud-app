When we tested this lesson, we broke a release. We waited 45
seconds and checked the Pods. Two were ready. We had asked for
two. So why did the rollout fail?

Those were the two old Pods. Let's walk through what happened
to the new one.

## Watch a rollout

A **rollout** replaces Pods when you change the Pod template.
Start with your local cluster. Confirm that the context is
`parcel-lab`. Open two terminals.

In the first terminal, watch the Pods:

```bash
kubectl get pods -l app=parcel-api --watch
```

In the second terminal, add an environment variable:

```bash
kubectl set env deployment/parcel-api DEPOT=north
kubectl rollout status deployment/parcel-api --timeout=120s
kubectl rollout history deployment/parcel-api
```

Look at the names in the first terminal. Kubernetes starts new Pods
with `DEPOT=north`. It removes the old ones as the new ones become
ready. It does not edit the environment of a running process.

## Give the probe the wrong path

In `k8s/deployment.yaml`, change `path: /health` to `path: /missing`.
Leave the application code alone.

```bash
cd ~/parcel-api
kubectl apply -f k8s/deployment.yaml
kubectl rollout status deployment/parcel-api --timeout=45s
```

After 45 seconds, `kubectl` should tell you it timed out. What
exactly timed out?

The command you ran in your terminal stopped waiting. Kubernetes
is still trying to roll out the change. Look for the new Pod
that shows `0/1`:

```bash
kubectl get pods -l app=parcel-api
kubectl describe pod POD_NAME
kubectl logs POD_NAME
```

Replace `POD_NAME` with the new Pod's name. When we tested this,
the first probe got a connection error while Uvicorn started.
The next few got `404`. At that point the app was running just
fine. We kept asking it for a route we never wrote.

| Probe | Question | What happens after repeated failures? |
| --- | --- | --- |
| Readiness | Can this Pod take requests? | The Service stops sending it new traffic. |
| Liveness | Does the container need a restart? | The kubelet restarts the container. |

Restarting Uvicorn will not fix a typo in the path.

## Go back to the last working version

```bash
kubectl rollout undo deployment/parcel-api
kubectl rollout status deployment/parcel-api --timeout=120s
kubectl get deployment parcel-api
```

Check for `2/2` ready replicas. Stop the watch with `Ctrl+C`.
You might see a warning about `last-applied-configuration`. A
rollback changes the running Deployment. It does not update your
file or the record that `kubectl apply` uses to compare changes.

Restore `/health` in `k8s/deployment.yaml`. Run
`kubectl apply -f k8s/deployment.yaml` again. Check that the rollout
finishes.

Go back to the command that applied the broken manifest.
`kubectl apply` succeeded. We gave Kubernetes a valid path to check.
It had to try the route to find out that our app returned `404`.
That is why I want the deployment job to wait for `rollout status`
and fail if the rollout fails.

Remove the local lab when you finish:

```bash
minikube delete -p parcel-lab
```
