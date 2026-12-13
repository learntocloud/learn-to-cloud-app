Replacing a Pod solved one problem and gave us another. If I gave
you the IP address of the Pod we just deleted, where would you
send your next request?

You could look up the new IP. You would have to do that again
the next time Kubernetes replaced the Pod. I would much rather
give you one name that keeps working. That is what a Kubernetes
**Service** gives us.

## Give the API a stable name

Save this as `~/parcel-api/k8s/service.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: tracking
spec:
  selector:
    app: parcel-api
  ports:
    - port: 80
      targetPort: 8000
```

`tracking` is the Service name. The selector finds Pods with the
label `app: parcel-api`. A client in the same namespace can now
request `http://tracking/parcels/101`.

```text
Client -> tracking:80 -> Ready Pod A:8000
                      or Ready Pod B:8000
```

```bash
cd ~/parcel-api
kubectl config current-context
```

Check that the context is `parcel-lab` before you apply the file.

```bash
kubectl apply -f k8s/service.yaml
kubectl get service tracking
kubectl get pods -l app=parcel-api -o wide
kubectl get endpointslices -l kubernetes.io/service-name=tracking
```

Compare the Pod IPs with the addresses in the EndpointSlice.
An **EndpointSlice** records the addresses and ports behind a Service.

## Reach the API from your computer

The default Service type is `ClusterIP`. Your laptop usually has
no route to that address. Open a temporary connection:

```bash
kubectl port-forward service/tracking 8080:80
```

Leave that terminal open. In a second terminal, run:

```bash
curl -sS http://127.0.0.1:8080/parcels/101
```

```output
{"status":"in transit"}
```

`kubectl` picks one Pod for this connection. Sending ten requests
through the same port forward does not test load balancing.
Stop the port forward with `Ctrl+C`.

## Find a selector mistake

Change the selector in `service.yaml` to `app: parcels`. Apply the
file again. Check the Pods and EndpointSlices. Both Pods can stay
ready while the Service has no matching addresses.

Restore `app: parcel-api`. Apply the file again. Confirm that both
addresses return.

When we tried this, the EndpointSlice went from two addresses to
`<unset>`. Both Pods were still running. Restarting the app would
have given us two more healthy Pods with the exact same labels.

One word in the Service selector was the entire problem.
