def build_recovery_plan(friction_code: str, row: dict) -> dict:
    product = row["product_name"]
    session_id = row["session_id"]
    chat = row.get("support_chat_or_review", "")
    retries = int(row.get("payment_retries", 0))
    dwell = int(row.get("dwell_time_sec", 0))
    promo_failed = int(row.get("promo_failed", 0))
    past_returns = int(row.get("past_returns", 0))

    plans = {
        "PAYMENT_FAILURE": {
            "friction_label": "Checkout Payment Friction",
            "owner_team": "Payments & Checkout Engineering",
            "root_cause": (
                f"Customer had {retries} failed payment attempt(s) at checkout "
                f"(signal: '{chat}'). High purchase intent blocked by technical/gateway friction."
            ),
            "recovery_action": "Send instant UPI deep-link + COD option + waive gateway convenience fee.",
            "recovery_probability": 0.62,
            "customer_message": (
                f"Hi ({session_id}), your payment for {product} didn't go through. "
                f"Complete it smoothly with 1-tap UPI or Cash on Delivery: [InstantCheckoutLink]"
            ),
            "internal_playbook": "Check payment gateway error code spike; enable fallback PSP route if failure > 5%."
        },
        "PRODUCT_UNCERTAINTY": {
            "friction_label": "Product & Sizing Uncertainty",
            "owner_team": "Product & Catalog Experience",
            "root_cause": (
                f"Spent {dwell}s on product/comparison loops with fit/spec hesitation "
                f"(signal: '{chat}')."
            ),
            "recovery_action": "Share fit/spec comparison card + free size/spec exchange assurance + chat assist.",
            "recovery_probability": 0.45,
            "customer_message": (
                f"Still deciding on {product}? Check our quick fit & spec guide or chat with a specialist—"
                f"plus enjoy hassle-free exchange if needed: [ProductAssistLink]"
            ),
            "internal_playbook": "Add clear size/compatibility callout on PDP and surface top verified buyer Q&As."
        },
        "DELIVERY_UNCERTAINTY": {
            "friction_label": "Delivery Timeline Uncertainty",
            "owner_team": "Supply Chain & Logistics Ops",
            "root_cause": (
                f"Checked delivery timelines and dropped off before paying "
                f"(signal: '{chat}')."
            ),
            "recovery_action": "Offer priority dispatch / guaranteed delivery window badge for active cart.",
            "recovery_probability": 0.48,
            "customer_message": (
                f"Need {product} on schedule? We've checked faster dispatch slots for your pin code—"
                f"lock in your delivery window here: [DeliverySlotLink]"
            ),
            "internal_playbook": "Verify hub stock availability and display accurate pin-code ETA earlier in the funnel."
        },
        "SHIPPING_FEE_SHOCK": {
            "friction_label": "Shipping / Extra Fee Friction",
            "owner_team": "Pricing & Conversion Growth",
            "root_cause": (
                f"Exited at checkout after shipping/handling charges appeared "
                f"(signal: '{chat}')."
            ),
            "recovery_action": "Apply time-bound free shipping / fee-waiver voucher on the cart.",
            "recovery_probability": 0.54,
            "customer_message": (
                f"Good news on your {product} cart—use code FREESHIP within 2 hours to waive delivery fees: [ResumeCartLink]"
            ),
            "internal_playbook": "Test transparent shipping estimate on cart drawer or bundle low-ticket items."
        },
        "PROMO_FRUSTRATION": {
            "friction_label": "Promo / Coupon Code Friction",
            "owner_team": "Promotions & CRM Marketing",
            "root_cause": (
                f"Encountered {promo_failed} failed promo code attempt(s) "
                f"(signal: '{chat}')."
            ),
            "recovery_action": "Auto-apply eligible equivalent discount code + clear eligibility note.",
            "recovery_probability": 0.58,
            "customer_message": (
                f"Looks like that code didn't apply to {product}. Here is an eligible offer (SAVE10) ready for your cart: [ApplyOfferLink]"
            ),
            "internal_playbook": "Show eligible coupons directly at checkout instead of letting invalid/expired codes fail silently."
        },
        "PRICE_COMPARISON": {
            "friction_label": "Price & Value Comparison Drop-Off",
            "owner_team": "Merchandising & Pricing",
            "root_cause": (
                f"Long session ({dwell}s) comparing price/value/offers before purchase "
                f"(signal: '{chat}')."
            ),
            "recovery_action": "Highlight bundle value, EMI/bank offers, and warranty/authenticity guarantee.",
            "recovery_probability": 0.36,
            "customer_message": (
                f"Compare value easily on {product}: view available bank/EMI offers and official warranty coverage here: [ValueSummaryLink]"
            ),
            "internal_playbook": "Benchmark competitor pricing/bundles and surface card/EMI savings clearly."
        },
        "RETURN_TRUST_GAP": {
            "friction_label": "Return & Exchange Trust Friction",
            "owner_team": "Customer Experience & Policy",
            "root_cause": (
                f"Checked return/exchange terms while having {past_returns} prior return(s) "
                f"(signal: '{chat}')."
            ),
            "recovery_action": "Provide clear step-by-step return/exchange summary + support link.",
            "recovery_probability": 0.40,
            "customer_message": (
                f"Have questions about returns or exchanges on {product}? See exact steps and timelines here: [ReturnPolicyLink]"
            ),
            "internal_playbook": "Simplify return policy wording and highlight eligible vs. non-eligible items upfront."
        },
        "PAST_SERVICE_FRICTION": {
            "friction_label": "Past Service / Post-Purchase Friction",
            "owner_team": "Customer Support & Retention",
            "root_cause": (
                f"Prior support/service friction may be affecting trust on this order "
                f"(signal: '{chat}')."
            ),
            "recovery_action": "Route to priority support queue + goodwill gesture before pushing promos.",
            "recovery_probability": 0.35,
            "customer_message": (
                f"We want your experience with {product} to go smoothly. Connect directly with our priority care team here: [PriorityCareLink]"
            ),
            "internal_playbook": "Avoid aggressive promo spam when a user has recent support/service issues; prioritize trust."
        },
    }

    return plans.get(friction_code, plans["PRODUCT_UNCERTAINTY"])
