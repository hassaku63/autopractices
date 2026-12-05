---
id: cspm-iac-scan-misses-drift
title: Do not treat a clean IaC scan as posture management; also check the live accounts for drift
domain: cspm
kind: anti-pattern
strength: official
status: draft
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
    retrieved_at: 2026-12-05
    quote: "Even as you manage your resources through CloudFormation, users can change those resources outside of CloudFormation."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

A clean IaC scan in CI is not evidence that a cloud account is configured safely. Scanners such as Trivy read Terraform, CloudFormation, Kubernetes, and similar files; they never see changes made later through a console, CLI, or other tool, whether by accident or under pressure during an incident. Keep scanning IaC before deployment, and also check the deployed state: run drift detection or posture checks against the live accounts.

## Decision questions

- Can anyone change resources outside the IaC pipeline? AWS's drift guide gives the example of editing an instance from the EC2 console, and notes that such edits may be accidental or made deliberately during urgent operational events. If people or tools other than the pipeline hold write access, assume drift happens.
- What does each check compare against? An IaC scan compares the files with rules. Drift detection compares live resources with the template. A posture check compares live resources with rules. Only the last two see the deployed state, and only the last one catches an insecure setting that the template itself contains.
- Which properties does drift detection actually cover? CloudFormation reports drift only for properties set explicitly in the template or its parameters, not for service defaults. To have a property tracked, set it explicitly even if the value is the default.
- Are any resources reported as `NOT_CHECKED`? Resource types without drift support are skipped, nested stacks need their own drift run, and some properties (for example `KMSKeyId`, Lambda code, secret values the service never returns) are never compared. Cover these gaps with a posture check of the live account.
- What happens after drift is found? Either change the resource back to match the template, or change the template (or import the resource) so the code describes reality again. Do not leave a reported drift unresolved, since it also makes later stack updates and deletions harder.
- Is misconfiguration scanning actually turned on? In Trivy, `trivy config` scans IaC directly, while the `image`, `fs`, and `repo` subcommands skip misconfiguration checks unless `--scanners misconfig` is passed.

## Misuse and limits

- An agent asked to "check that the cloud setup is secure" that only runs an IaC scanner on the repository has checked the intent, not the account. Say which of the two was checked.
- Do not replace the IaC scan with live checks. Scanning the files is still the cheapest place to stop a bad setting before it reaches any account.
- Stack drift detection only looks at resources the stack manages. Resources created entirely by hand, outside any stack, need an account-wide posture check or inventory.
- A stack reported as `IN_SYNC` matches its template. It is not proof that the template is secure.
- Drift results can contain false positives: service-supplied default values in arrays, values that are equal but written differently (1024 MB vs 1 GB), and attachments that cross stacks. Check a reported drift before you revert it.
- CloudFormation drift detection is one provider's example. The same practice applies to other IaC tools and providers through their own state comparison or a posture scanner.
