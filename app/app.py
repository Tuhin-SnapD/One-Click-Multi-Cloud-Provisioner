"""Small status application deployed by the provisioner."""

import os
import socket
import time

from flask import Flask, jsonify, render_template_string


app = Flask(__name__)
STARTED_AT = time.monotonic()

PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark">
  <title>One Click · Service Status</title>
  <style>
    :root { color-scheme: dark; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; color: #eef5ff; background: radial-gradient(900px 520px at 82% -8%, #1e4c58 0%, transparent 65%), radial-gradient(760px 450px at -12% 80%, #163b4d 0%, transparent 65%), #08111d; }
    .shell { width: min(1120px, calc(100% - 48px)); margin: 0 auto; padding: 34px 0 42px; }
    header { display: flex; align-items: center; justify-content: space-between; gap: 24px; }
    .brand { display: flex; align-items: center; gap: 12px; font-weight: 700; letter-spacing: -.02em; }
    .mark { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 12px; color: #06151c; background: linear-gradient(135deg, #75e2c3, #71b7ff); font-size: 20px; }
    .brand small { display: block; margin-top: 3px; color: #8199b0; font-size: 11px; font-weight: 600; letter-spacing: .13em; text-transform: uppercase; }
    .env { border: 1px solid #27534e; border-radius: 999px; padding: 8px 12px; color: #a4efd9; background: #102823; font-size: 12px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
    main { padding-top: 78px; }
    .eyebrow { color: #79dec2; font-size: 12px; font-weight: 700; letter-spacing: .17em; text-transform: uppercase; }
    h1 { max-width: 740px; margin: 16px 0 14px; font-size: clamp(40px, 6vw, 68px); line-height: 1.02; letter-spacing: -.055em; }
    .lede { max-width: 690px; margin: 0; color: #a8bbcf; font-size: 18px; line-height: 1.65; }
    .status-card { display: flex; align-items: center; justify-content: space-between; gap: 24px; margin-top: 42px; padding: 24px 26px; border: 1px solid #244052; border-radius: 20px; background: linear-gradient(115deg, rgba(18, 42, 54, .88), rgba(15, 29, 47, .88)); box-shadow: 0 24px 70px rgba(0,0,0,.22); }
    .status-label { color: #91a9bf; font-size: 13px; }
    .status-value { margin-top: 8px; font-size: 22px; font-weight: 700; }
    .healthy { display: flex; align-items: center; gap: 9px; padding: 10px 14px; border: 1px solid #29664f; border-radius: 999px; color: #a5f2d4; background: #102d24; font-size: 13px; font-weight: 700; }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: #55dfa8; box-shadow: 0 0 14px #55dfa8; }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 18px; }
    .tile { min-height: 136px; padding: 20px; border: 1px solid #1d3448; border-radius: 18px; background: rgba(13, 27, 43, .88); }
    .tile-label { color: #88a0b7; font-size: 12px; font-weight: 700; letter-spacing: .11em; text-transform: uppercase; }
    .tile-value { margin-top: 17px; font-size: 19px; font-weight: 700; overflow-wrap: anywhere; }
    .tile-note { margin-top: 7px; color: #7e97ae; font-size: 13px; }
    .links { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 34px; }
    .link { padding: 10px 14px; border: 1px solid #2b475f; border-radius: 11px; color: #c7d8e8; background: rgba(15, 32, 50, .75); font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 13px; text-decoration: none; }
    .link:hover { border-color: #58cbb1; color: #e9fff8; }
    footer { display: flex; justify-content: space-between; gap: 20px; margin-top: 70px; padding-top: 18px; border-top: 1px solid #1a2c3e; color: #6e859d; font-size: 12px; }
    @media (max-width: 720px) { .shell { width: min(100% - 32px, 540px); padding-top: 22px; } main { padding-top: 58px; } .grid { grid-template-columns: 1fr; } .status-card { align-items: flex-start; flex-direction: column; } footer { flex-direction: column; } }
  </style>
</head>
<body>
  <div class="shell">
    <header>
      <div class="brand"><span class="mark">↗</span><span>One Click<small>Multi-Cloud Provisioner</small></span></div>
      <div class="env">{{ environment }}</div>
    </header>
    <main>
      <div class="eyebrow">Service overview</div>
      <h1>Your service is up.</h1>
      <p class="lede">A compact status surface for the sample application deployed by Terraform and Ansible. Nginx accepts web traffic and forwards requests to Gunicorn.</p>
      <section class="status-card" aria-label="Application health">
        <div><div class="status-label">Application health</div><div class="status-value">All systems operational</div></div>
        <div class="healthy"><span class="dot"></span> HEALTHY</div>
      </section>
      <section class="grid" aria-label="Runtime details">
        <article class="tile"><div class="tile-label">Environment</div><div class="tile-value">{{ environment }}</div><div class="tile-note">Selected Terraform workspace</div></article>
        <article class="tile"><div class="tile-label">Instance</div><div class="tile-value">{{ hostname }}</div><div class="tile-note">Serving this request</div></article>
        <article class="tile"><div class="tile-label">Runtime</div><div class="tile-value">Nginx + Gunicorn</div><div class="tile-note">Flask application on localhost</div></article>
      </section>
      <nav class="links" aria-label="Application endpoints">
        <a class="link" href="/healthz">/healthz</a>
        <a class="link" href="/api/status">/api/status</a>
      </nav>
    </main>
    <footer><span>Sample application · One Click Multi-Cloud Provisioner</span><span>Health endpoint verified after deployment</span></footer>
  </div>
</body>
</html>
"""


def runtime_details():
    return {
        "environment": os.getenv("ENVIRONMENT", "local"),
        "hostname": socket.gethostname(),
        "uptime_seconds": int(time.monotonic() - STARTED_AT),
    }


@app.get("/")
def home():
    return render_template_string(PAGE, **runtime_details())


@app.get("/healthz")
def healthz():
    return jsonify({"status": "healthy", **runtime_details()})


@app.get("/api/status")
def status():
    return jsonify({
        "service": "one-click-multicloud-provisioner",
        "version": "1.0.0",
        "status": "running",
        **runtime_details(),
    })


if __name__ == "__main__":
    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=False,
    )
