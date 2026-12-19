We took two shortcuts with Minikube. We copied an image straight
from your computer to the node. Then we kept a terminal open
to reach the API.

I like both shortcuts for local development. But nobody should
have to keep a terminal open so a customer can track a package.

With a managed Kubernetes service, your provider runs the control
plane. You still have to decide how the nodes get the image and
how customers reach the app. We will try the first part in the
cloud and draw out the second.

> [!WARNING]
> Check the hourly cost before you create a cluster. Include the
> control plane, nodes, disks, and networking. Set a cleanup reminder.
> Do not leave the cluster running for the rest of the phase.

## Connect to a practice cluster

Use one provider. Create a small lab cluster with the quickstart
for your cloud. Stop before you deploy its sample app. Use the
quickstart's instructions to configure `kubectl`.

| Provider | Service | Setup |
| --- | --- | --- |
| Azure | [Azure Kubernetes Service](https://learn.microsoft.com/azure/aks/) | [AKS quickstart](https://learn.microsoft.com/azure/aks/learn/quick-kubernetes-deploy-cli) |
| AWS | [Amazon EKS](https://aws.amazon.com/eks/) | [EKS quickstart](https://docs.aws.amazon.com/eks/latest/userguide/getting-started-console.html) |
| Google Cloud | [Google Kubernetes Engine](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/kubernetes-engine-overview) | [GKE quickstart](https://docs.cloud.google.com/kubernetes-engine/docs/learn/cymbal-books/lp1/containerize) |

```bash
kubectl config current-context
kubectl get nodes -L kubernetes.io/arch
```

Confirm that the context names your lab cluster. Check the node
architecture. If you built the image on an Arm laptop and the node
uses `amd64`, build for `linux/amd64` before you push the image again.

## Deploy the parcel API

Give the node identity permission to pull images from your practice
repository. In `~/parcel-api/k8s/deployment.yaml`, replace
`parcel-api:v1` with the full image name from your cloud registry.
Keep the Service internal for this exercise.

```bash
cd ~/parcel-api
kubectl apply -f k8s/
kubectl rollout status deployment/parcel-api --timeout=180s
kubectl port-forward service/tracking 8080:80
```

Request `http://127.0.0.1:8080/parcels/101` from another terminal.
Check the status of the package. Stop the port forward with `Ctrl+C`.

## Plan the public route

How would someone without `kubectl` use the API? In Phase 4, a
reverse proxy handled HTTPS. In Kubernetes, the
[Gateway API](https://kubernetes.io/docs/concepts/services-networking/gateway/)
does that job with three resources:

- A **GatewayClass** names the controller that runs the proxy or
  load balancer. Your provider usually supplies it.
- A **Gateway** opens a listener, such as HTTPS on port `443`.
  It also holds the TLS certificate.
- An **HTTPRoute** sends requests for a host and path to a Service.

Older guides use **Ingress** for this. The Kubernetes project froze
the Ingress API and recommends Gateway API instead. The widely used
Ingress-NGINX controller was retired in March 2026.

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: tracking
spec:
  parentRefs:
    - name: public-gateway
  hostnames:
    - tracking.example.com
  rules:
    - backendRefs:
        - name: tracking
          port: 80
```

```text
https://tracking.example.com/parcels/101
               |
               v
Gateway: load balancer or proxy with a trusted TLS certificate
               |
               v
       HTTPRoute -> Service tracking:80
               |
               v
          Ready Pod:8000
```

Each provider has its own Gateway controller:

| Provider | Gateway controller |
| --- | --- |
| Azure | [Application routing add-on with Gateway API](https://learn.microsoft.com/azure/aks/app-routing-gateway-api) |
| AWS | [AWS Load Balancer Controller](https://kubernetes-sigs.github.io/aws-load-balancer-controller/latest/guide/gateway/gateway/) |
| Google Cloud | [GKE Gateway controller](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/gateway-api) |

Run `kubectl get gatewayclass` on your lab cluster. An empty list
means that no controller is installed yet. Without one, you can
apply a valid Gateway and wait all day for an address.

Draw this path for your provider. Mark where DNS points and where
the certificate belongs. Which GatewayClass will your Gateway use?

## Clean up

Check the context again. Run `kubectl delete -f k8s/`. Delete the
practice cluster with your provider's cleanup instructions. Remove
the practice registry if you created it for this exercise.

Check the console for leftover disks, load balancers, and public
IPs. Keep the two YAML files. You will use them for a local check.
