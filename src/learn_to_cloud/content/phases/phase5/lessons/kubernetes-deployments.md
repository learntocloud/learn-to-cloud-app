If I delete one of two Pods, how many Pods do I have left?

The answer depends on when you check. In this exercise, pay
attention to the names of the Pods. If you only look at the
count, you might miss the whole thing.

## Start a local cluster

Install [Minikube](https://minikube.sigs.k8s.io/docs/start/) and
`kubectl`. Start Docker. Run these commands on the computer where
you built `parcel-api:v1`:

```bash
cd ~/parcel-api
minikube start -p parcel-lab --driver=docker
kubectl config current-context
kubectl cluster-info
kubectl get nodes
```

Your **context** tells `kubectl` which cluster to use. Check that
the context is `parcel-lab`. Wait for the node to show `Ready`.

There is a small detail here that is easy to miss. You built
`parcel-api:v1` on your computer. Minikube runs on that same
computer, but its node has its own set of images. We need to
give it a copy:

```bash
minikube -p parcel-lab image load parcel-api:v1
```

## Write a Deployment

A **manifest** is a file that describes a Kubernetes object.
Create a directory named `k8s`. Save this as `k8s/deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: parcel-api
spec:
  replicas: 2
  selector:
    matchLabels:
      app: parcel-api
  template:
    metadata:
      labels:
        app: parcel-api
    spec:
      containers:
        - name: api
          image: parcel-api:v1
          ports:
            - containerPort: 8000
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
```

The `template` describes each new Pod. The **label** `app: parcel-api`
identifies those Pods. The **selector** tells the Deployment which
Pods belong to it. Those two values must match.

The **readiness probe** sends an HTTP request to `/health`. It tells
Kubernetes when this Pod can take traffic.

```bash
kubectl apply -f k8s/deployment.yaml
kubectl rollout status deployment/parcel-api --timeout=120s
kubectl get deployment parcel-api
kubectl get pods -l app=parcel-api -o wide
```

Look for `2/2` in the Deployment's `READY` column. Each Pod should
show `1/1`. Each has one ready container.

## Remove one Pod

Copy one Pod name. Replace `POD_NAME` below. Keep the Deployment.

```bash
kubectl delete pod POD_NAME
kubectl get pods -l app=parcel-api
```

Compare the names and the `AGE` column with your first list.
Kubernetes created a new Pod because the Deployment still asks
for two replicas.

If a Pod does not start, run `kubectl describe pod POD_NAME` with
its new name. Read **Events** at the bottom. If you see
`ImagePullBackOff`, check the tag you loaded into Minikube.

What if you actually wanted one copy of the API? You could spend
the afternoon deleting Pods. The Deployment would still ask for
two. The line you would change is `replicas: 2`.

Leave both replicas running. We need them for the next exercise.
