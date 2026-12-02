SSH lets you administer a remote computer through an encrypted connection.
It is a common way to work with cloud virtual machines (VMs) without
accessing their console directly.

## Why use SSH?

Secure Shell (SSH) protects the connection between your computer and the
remote VM. It lets you run commands on the VM as an authorized user. This
is useful for tasks such as checking a service, installing software, or
deploying an application.

SSH commonly uses a key pair to verify your identity. The public key is
configured for the VM or your cloud account. The matching private key
stays on your computer. Never share or upload your private key. Some
providers offer other approved methods, such as a browser-based terminal
or identity-backed access.

## Connect using your provider's workflow

Cloud providers can manage SSH access in different ways. Start with the
provider's recommended connection instructions for your VM. They tell you
which account, address, key, and connection method to use. Do not assume
that a command or key from another VM will work.

For a VM configured for direct SSH, a command may look like this:

```bash
ssh -i path/to/private-key username@vm-address
```

Replace each placeholder with the values from your provider. The username
is the account on the VM. The address is the VM's reachable host name or
IP address. The `-i` option selects your private key. Your provider may
instead give you a command that manages the key or uses a different access
method.

The first time you connect, SSH may ask you to confirm the VM's host key.
This helps you check that you reached the expected VM. Verify its
fingerprint using your provider's instructions before accepting it. After
the connection succeeds, commands run on the remote VM until you enter
`exit` or close the session.

## Practice a remote session

Use the Azure, AWS, or Google Cloud guide in this topic's further reading.
Follow its steps for a VM that you are allowed to access. Then:

1. Identify the provider-approved connection method, VM address, and
   username.
2. Connect to the VM. Keep private keys and other credentials private.
3. Run `whoami` and `hostname` to check which account and VM you reached.
4. Enter `exit` to end the remote session.

If the connection fails, read the error and check the provider's
instructions. A timeout can mean the VM is stopped or its network rules
block access. An authentication error can mean you used the wrong account,
key, or connection method. Do not weaken network rules or share a key to
work around an error.

## Check your understanding

Explain why SSH is useful for remote administration. What does the private
key do, and which computer should keep it? Name two details from your
provider's instructions that you need before connecting.
