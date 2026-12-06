---
id: cspm-iac-scan-misses-drift
title: Do not treat IaC scanning as posture management; also check the live accounts, where changes made outside IaC appear
domain: cspm
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://trivy.dev/docs/latest/scanner/misconfiguration/
    title: Misconfiguration Scanning
    publisher: Aqua Security (Trivy)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Trivy provides built-in checks to detect configuration issues in popular Infrastructure as Code files, such as: Docker, Kubernetes, Terraform, CloudFormation, and more."
    license: unknown
  - url: https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.md
    title: Detect unmanaged configuration changes to stacks and resources with drift detection
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Even as you manage your resources through CloudFormation, users can change those resources outside of CloudFormation."
    license: unknown
  - url: https://learn.microsoft.com/en-us/azure/defender-for-cloud/concept-cloud-security-posture-management
    title: Cloud Security Posture Management (CSPM) - Microsoft Defender for Cloud
    publisher: Microsoft
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Defender for Cloud continually assesses your cloud infrastructure against security standards defined for your Azure subscriptions, Amazon Web Services (AWS) accounts, and Google Cloud Platform (GCP) projects."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

A clean IaC scan in CI is not evidence that a cloud account is configured safely. Scanners such as Trivy read Terraform, CloudFormation, Kubernetes, and similar files; they never see changes made later through a console, CLI, or other tool, whether by accident or under pressure during an incident. Keep scanning IaC before deployment, and also check the live accounts: posture management assesses deployed resources against security standards, and drift detection shows where a stack differs from its template.

## Decision questions

- Can anyone change resources outside the IaC pipeline? AWS's drift guide gives the example of editing an instance from the EC2 console, and notes that such edits may be accidental or made deliberately during urgent operational events. If people or tools other than the pipeline hold write access, assume drift happens.
- What does each check compare against? An IaC scan compares the files with rules, so it can catch an insecure setting written in the template, but it never sees the deployed state. A posture management tool assesses the resources in the accounts against security standards; Microsoft Defender for Cloud, for example, does this continually for Azure subscriptions, AWS accounts, and GCP projects, and reports misconfigurations as recommendations. Drift detection compares live resources with the template, so it sees changes made outside the pipeline, but a live setting that matches an insecure template is not reported.
- Which properties does drift detection actually cover? Taking CloudFormation as the example, it reports drift only for properties set explicitly in the template or its parameters, not for service defaults. Write the property into the template (or pass it as a parameter) when you want it watched for drift, including when you keep the service's default value.
- What does drift detection leave out? Resource types without drift support are reported as `NOT_CHECKED`, nested stacks need their own drift run, and some properties (for example `KMSKeyId`, Lambda code, secret values the service never returns) are never compared.
- What happens after drift is found? Either change the resource back to match the template, or change the template (or import the resource) so the code describes reality again. Do not leave a reported drift unresolved, since it also makes later stack updates and deletions harder.
- Is misconfiguration scanning actually turned on? In Trivy, `trivy config` scans IaC directly, while the `image`, `fs`, and `repo` subcommands skip misconfiguration checks unless `--scanners misconfig` is passed.

## Misuse and limits

- If an agent asked to "check that the cloud setup is secure" only runs an IaC scanner on the repository, it has checked the intent, not the account. Say which of the two was checked.
- Do not replace the IaC scan with drift detection or a posture tool. Drift detection only compares the live resources with the template, and a posture tool looks at what is already deployed; checking the template against rules before deployment is the IaC scan's job.
- Stack drift detection only looks at resources the stack manages. Resources created entirely by hand, outside any stack, are not covered by it; the posture assessment of the account is the check that looks at them.
- `IN_SYNC` means that each resource that supports drift detection matches its template, for the properties that are set explicitly. When a stack has nothing that can be drift-checked, CloudFormation still reports `IN_SYNC`. Neither case is proof that the template is secure.
- Drift results can contain false positives: service-supplied default values in arrays, values that are equal but written differently (1024 MB vs 1 GB), and attachments that cross stacks. Check a reported drift before you revert it.
- The drift details above are CloudFormation's, cited as an example; the sources here do not describe drift detection in other IaC tools.
