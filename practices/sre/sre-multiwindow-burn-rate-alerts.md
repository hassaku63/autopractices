---
id: sre-multiwindow-burn-rate-alerts
title: Page on SLO error-budget burn rate over a long and a short window, not on a raw error-rate threshold
domain: sre
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://sre.google/workbook/alerting-on-slos/
    title: "The Site Reliability Workbook, Chapter 5: Alerting on SLOs"
    publisher: Steven Thurgood with Jess Frame, Anthony Lenton, Carmela Quinito, Anton Tolchanov, and Nejc Trdin (Google)
    kind: individual
    tier: 2
    retrieved_at: 2026-12-05
    quote: "In most cases, we believe that the multiwindow, multi-burn-rate alerting technique is the most appropriate approach to defending your application’s SLOs."
    license: CC-BY-NC-ND-4.0
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

A page that fires when the error rate over a short window reaches the SLO's allowed error rate goes off for events that barely touch the error budget, and a fixed `for:` duration misses errors that come and go. Alert on burn rate instead: page when the budget burns fast over both a long window and a short window about 1/12 as long, open a ticket for slower burn, and let the short window end the alert soon after recovery.

## Decision questions

- What should wake someone up? The chapter defines the goal as being told about events that use up a large share of the error budget. It judges each alerting rule on four things: precision, recall, detection time, and reset time.
- Why not keep a simple threshold, widen the window, or add a duration? With a 99.9% SLO and a 10-minute window, a 0.1% error rate for 10 minutes pages while spending only 0.02% of the monthly budget, and the authors say such a rule could page 144 times a day while the SLO is still met. A 36-hour window keeps firing for about 36 hours after a full outage ends. A one-hour duration pages a full outage after the same hour as a 0.2% one, and the timer restarts whenever the error rate dips back within the SLO, so recurring 5-minute spikes of total failure never alerted in the chapter's example.
- What is burn rate? It is how fast the service spends its error budget compared with the SLO: at a burn rate of 1, the budget runs out exactly at the end of the SLO window. Thresholds in the rule are the burn rate multiplied by the allowed error ratio.
- Which numbers to start with? For a 99.9% SLO over 30 days, the chapter's starting point is to page at burn rate 14.4 over 1 hour with a 5-minute short window (2% of the budget), page at burn rate 6 over 6 hours with a 30-minute short window (5%), and open a ticket at burn rate 1 over 3 days with a 6-hour short window (10%). The authors say the right numbers depend on the service and on how many pages on-call already gets.
- Page or ticket? If the budget would be gone within hours or a few days, page. Otherwise a ticket handled the next working day fits better. For busier services, or depending on weekend and holiday on-call, the authors suggest the 6-hour window may also be a ticket.
- What does the short window buy? It checks that the budget is still being spent when the alert fires. In the chapter's example, the page stops five minutes after the errors stop rather than an hour later.
- How many services do you run? The authors strongly advise against tuning windows and burn rates for each service separately. Choose one set of parameters for all services, and group request types into a few buckets with similar availability and latency targets.

## Misuse and limits

- Low traffic breaks the signal. At 10 requests per hour, one failed request is a 10% hourly error rate, a 1,000x burn rate against a 99.9% SLO, and pages at once. The chapter's options are synthetic traffic, monitoring related services as one group, client retries with exponential backoff and jitter or fallback paths, and a lower SLO or a longer alerting window.
- The starting thresholds break down at extreme targets. With a 90% availability target, a full outage spends only 1.4% of the budget in an hour, so the 2%-in-one-hour page can never fire. At 99.999% a month, a full outage spends the whole budget in 26 seconds, faster than alerting can respond; the defense there is a design that makes full outages unlikely, such as rolling changes out to a small share of users first.
- This does not ban duration clauses outright. The authors note they can occasionally help filter noise over very short durations, as long as their drawbacks are understood.
- The scheme has costs: many windows, thresholds, and burn rates to manage, and rates over long windows can be expensive to compute. If several burn-rate conditions can be true at once, suppress duplicates so one incident does not send several notifications.
- The examples use Prometheus syntax, but the authors say the approach works in any alerting framework.
