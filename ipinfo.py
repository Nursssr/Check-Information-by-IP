from sanic import Sanic, response
from user_agents import parse
import httpx
import os

app = Sanic("IP_Info_Service")

@app.get("/")
async def index(request):
    file_path = os.path.join(os.path.dirname(__file__), "index.html")
    return await response.file(file_path)

@app.get("/my-ip")
async def get_my_ip(request):
    ip = request.headers.get("x-forwarded-for")
    if ip:
        ip = ip.split(",")[0].strip()
    else:
        ip = request.headers.get("x-real-ip", request.remote_addr)

    if not ip:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get("https://ipwho.is/")
                data = resp.json()
                ip = data.get("ip")
        except httpx.RequestError as e:
            return response.json({"error": f"Не удалось определить IP: {e}"}, status=502)

    return response.json({"ip": ip})

@app.get("/ip/<ip_address>")
async def ip_info(request, ip_address: str):
    url = f"https://ipwho.is/{ip_address}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url)
        data = resp.json()
    except httpx.RequestError as e:
        return response.json({"error": f"Ошибка обращения к ipwho.is: {e}"}, status=502)

    if not data.get("success", True):
        return response.json({"error": data.get("message", "Некорректный IP")}, status=400)

    return response.json({
        "ip": data.get("ip"),
        "continent": data.get("continent"),
        "country": data.get("country"),
        "region": data.get("region"),
        "city": data.get("city"),
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "asn": data.get("connection", {}).get("asn"),
        "org": data.get("connection", {}).get("org"),
        "isp": data.get("connection", {}).get("isp"),
        "timezone": data.get("timezone", {}).get("id"),
        "currency": data.get("currency", {}).get("name"),
    })

@app.get("/user-device")
async def user_device(request):
    ua = parse(request.headers.get("user-agent", "Unknown"))
    return response.json({
        "raw_user_agent": request.headers.get("user-agent", "Unknown"),
        "device_brand": ua.device.brand,
        "device_model": ua.device.model,
        "device_family": ua.device.family,
        "os_family": ua.os.family,
        "os_version": ua.os.version_string,
        "browser_family": ua.browser.family,
        "browser_version": ua.browser.version_string,
        "is_mobile": ua.is_mobile,
        "is_tablet": ua.is_tablet,
        "is_pc": ua.is_pc,
        "is_bot": ua.is_bot
    })

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True, auto_reload=True)
