# One-Week Phoenix Beta Plan

## Definition of done

At the end of the week, a beta seller can register, create a workspace, create a
master product, generate marketplace copy with AI, export a draft to Etsy when
credentials permit, see trial/credit status, and submit feedback.

The week does not include OMS, inventory, shipping, the full pricing engine,
advanced reporting, or additional marketplaces.

## Technical group

1. Secure and test accounts and tenant isolation.
2. Deliver the master product API and product editor contract.
3. Deliver metered AI generation.
4. Deliver Etsy OAuth and draft listing export.
5. Add deployment, monitoring, analytics, and the seller-facing UI.

Technical release gates:

- All automated tests pass.
- No cross-tenant read or write access.
- Channel credentials are encrypted at rest.
- Failed AI requests do not consume credits.
- Production settings pass Django deployment checks.

## Marketing group

1. Publish one clear promise: create and optimize an Etsy listing from one
   product workspace.
2. Recruit ten Etsy beta sellers before broad promotion.
3. Prepare a short product demo and onboarding email.
4. Test Starter ($19) and Professional ($39) willingness to pay.
5. Track visit-to-signup and trial-to-activated-user conversion.

## Feedback and product discovery group

1. Interview at least five target sellers.
2. Observe each seller creating one real listing.
3. Record time-to-first-product and time-to-first-AI-output.
4. Tag feedback as bug, usability, AI quality, or feature request.
5. Only promote repeated, high-impact problems into the product backlog.

## Daily operating loop

Feedback and observed usage determine product priority. Technical ships the
smallest validated improvement. Marketing communicates the outcome and recruits
the next users. New usage data returns to feedback review the same day.

## External dependency

Etsy Commercial API Access and Etsy Apps placement are controlled by Etsy and
cannot be guaranteed within one week. CSV/manual draft export remains the beta
fallback until production access is approved.
