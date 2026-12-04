import json, logging, re, urllib.request
from utils import config
log = logging.getLogger("uvicorn.error")

def wa_number(n: str) -> str:
    d = re.sub(r"\D", "", n or "")
    return "92" + d[1:] if d.startswith("0") else d

def send_whatsapp(to: str, text: str) -> None:
    """WhatsApp Cloud API text message; logs instead when not configured."""
    to = wa_number(to)
    if not to: return
    if not (config.WHATSAPP_TOKEN and config.WHATSAPP_PHONE_ID):
        log.warning("WHATSAPP (not configured) to=%s: %s", to, text); return
    req = urllib.request.Request(f"https://graph.facebook.com/v20.0/{config.WHATSAPP_PHONE_ID}/messages",
        data=json.dumps({"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}).encode(),
        headers={"Authorization": "Bearer " + config.WHATSAPP_TOKEN, "Content-Type": "application/json"})
    try: urllib.request.urlopen(req, timeout=10)
    except Exception: log.exception("WhatsApp send failed")

def order_email_text(name: str, o: dict) -> str:
    lines = "\n".join(f"- {i['product_name']} ({i['size']}, {i['color']}) x {i['quantity']}: Rs. {i['unit_price'] * i['quantity']:,.0f}" for i in o["items"])
    disc = f"Discount: -Rs. {o['discount']:,.0f}\n" if o["discount"] else ""
    return (f"Hi {name},\n\nThank you for your order #{o['id']} at FlexStep.\n\n{lines}\n\nSubtotal: Rs. {o['subtotal']:,.0f}\n{disc}"
            f"Shipping: Rs. {o['shipping']:,.0f}\nTotal: Rs. {o['total']:,.0f} (cash on delivery)\n\n"
            f"Delivering to: {o['ship_name']}, {o['ship_address']}, {o['ship_city']}\n\nWe will message you when it ships.\nFlexStep - Step Ahead")
