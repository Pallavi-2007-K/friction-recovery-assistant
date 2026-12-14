import pandas as pd
from src.recovery_actions import build_recovery_plan


def classify_friction_code(row: pd.Series) -> str:
    action = str(row.get("last_action", ""))
    retries = int(row.get("payment_retries", 0))
    promo_failed = int(row.get("promo_failed", 0))
    dwell = int(row.get("dwell_time_sec", 0))
    past_returns = int(row.get("past_returns", 0))

    if action == "Payment_Failed" or retries >= 1:
        return "PAYMENT_FAILURE"
    if action == "Promo_Code_Error" or promo_failed >= 1:
        return "PROMO_FRUSTRATION"
    if action == "Checked_Delivery_Date":
        return "DELIVERY_UNCERTAINTY"
    if action == "Shipping_Fee_Exit":
        return "SHIPPING_FEE_SHOCK"
    if action == "Post_Purchase_Complaint":
        return "PAST_SERVICE_FRICTION"
    if action == "Return_Policy_Check" or (past_returns >= 2 and action != "Product_Page_Loop"):
        return "RETURN_TRUST_GAP"
    if action == "Price_Comparison_Tabs":
        return "PRICE_COMPARISON"
    if action == "Product_Page_Loop" or dwell >= 350:
        return "PRODUCT_UNCERTAINTY"
    return "PRODUCT_UNCERTAINTY"


def compute_friction_score(row: pd.Series, friction_code: str) -> int:
    base_scores = {
        "PAYMENT_FAILURE": 82,
        "PROMO_FRUSTRATION": 76,
        "DELIVERY_UNCERTAINTY": 74,
        "PAST_SERVICE_FRICTION": 78,
        "SHIPPING_FEE_SHOCK": 70,
        "PRODUCT_UNCERTAINTY": 66,
        "PRICE_COMPARISON": 62,
        "RETURN_TRUST_GAP": 64,
    }
    score = base_scores.get(friction_code, 60)

    retries = int(row.get("payment_retries", 0))
    promo_failed = int(row.get("promo_failed", 0))
    dwell = int(row.get("dwell_time_sec", 0))
    cart_val = float(row.get("cart_value", 0))

    score += min(retries * 5, 15)
    score += min(promo_failed * 4, 8)
    if dwell >= 400:
        score += 5
    if cart_val >= 20000:
        score += 5

    return max(10, min(99, score))


def score_dataset(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    cleaned["cart_value"] = pd.to_numeric(cleaned["cart_value"], errors="coerce").fillna(0)
    cleaned["payment_retries"] = pd.to_numeric(cleaned["payment_retries"], errors="coerce").fillna(0).astype(int)
    cleaned["dwell_time_sec"] = pd.to_numeric(cleaned["dwell_time_sec"], errors="coerce").fillna(0).astype(int)
    cleaned["promo_failed"] = pd.to_numeric(cleaned["promo_failed"], errors="coerce").fillna(0).astype(int)
    cleaned["past_returns"] = pd.to_numeric(cleaned["past_returns"], errors="coerce").fillna(0).astype(int)

    rows_out = []
    for _, r in cleaned.iterrows():
        code = classify_friction_code(r)
        score = compute_friction_score(r, code)
        tier = "HIGH" if score >= 80 else ("MEDIUM" if score >= 65 else "LOW")
        plan = build_recovery_plan(code, r.to_dict())
        est_recoverable_amt = round(float(r["cart_value"]) * plan["recovery_probability"], 2)

        rows_out.append({
            "friction_code": code,
            "friction_label": plan["friction_label"],
            "friction_score": score,
            "risk_tier": tier,
            "owner_team": plan["owner_team"],
            "root_cause": plan["root_cause"],
            "recovery_action": plan["recovery_action"],
            "recovery_probability": plan["recovery_probability"],
            "est_recoverable_value": est_recoverable_amt,
            "customer_message": plan["customer_message"],
            "internal_playbook": plan["internal_playbook"],
        })

    out_df = pd.concat([cleaned.reset_index(drop=True), pd.DataFrame(rows_out)], axis=1)
    return out_df.sort_values(by=["friction_score", "cart_value"], ascending=[False, False]).reset_index(drop=True)
