# Account-level GitHub Actions restriction

## Current owner-reported status

The owner reports that a support ticket has **already been submitted**. They also
reported a $0/$0 Actions budget with “Usage blocked” and a payment-method requirement
for editing that budget. Those account details were supplied by the owner; this
finalization did not inspect or change billing settings, add payment methods,
enable paid services, bypass restrictions or retry rejected dispatches.

Remote CI remains externally blocked until an actual successful run is verified.
It is not a software release blocker when corresponding local checks pass. The
historical diagnostic/request draft below is retained for context; it is not a
request to submit another ticket. No support message was sent by this automation.

The source repository is public and its CI workflow is active. On 2026-10-30,
GitHub rejected a manual dispatch before creating a run. Repository-level Actions
permissions were checked and reported `enabled: true`, `allowed_actions: all`.
Changing workflow YAML or adding a runner does not resolve the reported account
restriction. Its cause has not been established.

## Message prepared for the account owner

Submit through [GitHub Support](https://support.github.com/contact), following
[GitHub's Actions support guidance](https://docs.github.com/en/actions/how-tos/get-support).
No support request has been sent by this project or its automation.

> Subject: Actions dispatch rejected for my account despite enabled repository Actions
>
> Account: Vasyl-Slyvka
>
> Repository: https://github.com/Vasyl-Slyvka/forensight-ai
>
> Workflow: https://github.com/Vasyl-Slyvka/forensight-ai/blob/main/.github/workflows/ci.yml
>
> On 2026-10-30 I attempted a manual dispatch using:
> `gh workflow run ci.yml --repo Vasyl-Slyvka/forensight-ai --ref main`
>
> GitHub returned HTTP 422: `Actions has been disabled for this user.`
> The affected endpoint is
> `POST /repos/Vasyl-Slyvka/forensight-ai/actions/workflows/402166886/dispatches`.
> The repository Actions permissions endpoint reports `enabled: true` and
> `allowed_actions: all`; the CI workflow is active. No workflow run ID or job logs
> exist because dispatch is rejected before a run is created.
>
> This is an open-source media provenance and analysis application. The workflow
> runs Python tests, frontend checks, local browser tests, and Docker smoke checks.
> It does not require paid AI-provider credentials or run paid provider calls.
>
> Please explain the account-level restriction and the steps required to restore
> Actions access for this repository.

Attach a plain-text copy of `.github/workflows/ci.yml` if requested. Do not include
local `.env` files, credentials, private uploads, or unredacted diagnostic bundles.

## After access is restored

```sh
gh workflow run ci.yml --repo Vasyl-Slyvka/forensight-ai --ref main
gh run list --repo Vasyl-Slyvka/forensight-ai --workflow ci.yml
```

Review every job before claiming CI success. Dependabot settings and public release
publication are independent of this verification; their existence does not mean a
workflow has executed.
