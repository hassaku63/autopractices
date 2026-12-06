---
id: k8s-secret-manifests-not-in-git
title: Do not commit or share Kubernetes Secret manifests that contain the secret data
domain: kubernetes
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://kubernetes.io/docs/concepts/security/secrets-good-practices/
    title: Good practices for Kubernetes Secrets
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Caution: Base64 encoding is not an encryption method, it provides no additional confidentiality over plain text."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

A `kind: Secret` manifest with its values filled in is as sensitive as the values themselves. The base64 in it hides nothing: anyone who can open the file can decode the secret, whether the file sits in a repository, a chat message, or a ticket. Keep such manifests out of version control and do not pass them around. Get the values into the cluster by a route that never writes them into a shared file.

## Decision questions

- Does a change add or edit a `kind: Secret` manifest whose `data` holds real values? Treat the file as the secret and keep it out of the repository.
- Do the base64 strings in a manifest look as if they protect the value? Decode one; the encoding offers no confidentiality.
- Was such a manifest already committed or sent to someone? Assume every person who could open that copy now has the values.

## Misuse and limits

- The rule concerns manifests that carry the secret data; it does not forbid Secret objects or a manifest without the values.
- The item names no replacement mechanism. The Kubernetes Secrets good practices page separately tells cluster administrators about keeping confidential data in a third-party store outside the cluster, mounted into Pods by the Secrets Store CSI Driver. It does not offer that as the answer to Secret manifests.
