Before you create a single cloud resource in this phase, set up a budget alert.
A budget does not stop your resources from running, and it does not cap your
bill. It emails you early so a forgotten VM or database costs you two dollars
instead of two hundred.

Pick one provider and use its section. You can ignore the other two.

## What thresholds to set

Set a small monthly amount that fits your learning comfort zone, such as $10 or
$20. Add three notification thresholds:

- **50% (actual):** your normal baseline check.
- **80% (actual):** time to audit what is still running.
- **100% (forecasted or actual):** stop and clean up now.

> [!WARNING]
> Billing data in every cloud lags by several hours, sometimes up to a day.
> Treat budget alerts as a safety net, not a replacement for deleting practice
> resources when you finish a lesson.

## Azure

1. Open the [Azure Portal](https://portal.azure.com/) and search for
   **Cost Management + Billing**.
2. Select your subscription, then open **Cost Management > Budgets** and select
   **Add**.
3. Give the budget a name like `ltc-phase4-monthly`, set the reset period to
   **Monthly**, and enter your monthly amount (for example, `10`).
4. On the **Set alerts** step, add:
   - `Actual` at `50%`
   - `Actual` at `80%`
   - `Forecasted` at `100%`
5. Enter your email address under **Alert recipients** and select **Create**.

Further reading:
[Create Azure budgets](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets).

## AWS

1. Open the [AWS Billing and Cost Management console](https://console.aws.amazon.com/billing/).
2. In the left menu, choose **Budgets**, then **Create budget**.
3. Choose **Customize (advanced)** and select **Cost budget**.
4. Name it `ltc-phase4-monthly`, keep **Monthly** and **Recurring**, and enter
   your monthly budgeted amount (for example, `10`).
5. Add three alert thresholds with your email address:
   - `50%` of budgeted amount (`Actual`)
   - `80%` of budgeted amount (`Actual`)
   - `100%` of budgeted amount (`Forecasted`)
6. Review and choose **Create budget**.

Further reading:
[Create AWS budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-create.html).

## Google Cloud

1. Open the [Google Cloud Billing console](https://console.cloud.google.com/billing)
   and select your billing account.
2. In the left menu, choose **Budgets & alerts**, then **Create budget**.
3. Name it `ltc-phase4-monthly` and scope it to your practice project.
4. Set the budget type to **Specified amount** and enter your monthly target
   (for example, `10`).
5. Keep or edit the thresholds to `50%` (Actual), `80%` (Actual), and `100%`
   (Forecasted).
6. Check **Email alerts to billing admins and users** and choose **Finish**.

Further reading:
[Create Google Cloud budget alerts](https://docs.cloud.google.com/billing/docs/how-to/budgets).

Confirm your monthly budget shows as active in the billing console with
50%, 80%, and 100% alerts pointed at an email address you actually check.
With your spending guardrails active, you are ready to launch, inspect,
and cleanly delete your first Linux VM from the CLI.
