import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()


EMAIL = "24f2001517@ds.study.iitm.ac.in"

ALLOWED_ORIGIN = "https://app-s2twjt.example.com"

RATE_LIMIT = 10
WINDOW = 10


# Store client request timestamps
client_buckets = {}



# -------------------------------
# Middleware 1 + 3 combined:
# Request Context + Rate Limit
# -------------------------------

@app.middleware("http")
async def request_context_and_rate_limit(
    request: Request,
    call_next
):

    # -------- Request ID --------

    request_id = request.headers.get(
        "X-Request-ID"
    )

    if not request_id:
        request_id = str(uuid.uuid4())


    # Save request id for endpoint
    request.state.request_id = request_id



    # -------- Rate Limit --------

    client_id = request.headers.get(
        "X-Client-Id",
        "anonymous"
    )

    now = time.time()


    if client_id not in client_buckets:
        client_buckets[client_id] = []


    # Remove expired requests
    client_buckets[client_id] = [
        t for t in client_buckets[client_id]
        if now - t < WINDOW
    ]


    if len(client_buckets[client_id]) >= RATE_LIMIT:

        return JSONResponse(
            status_code=429,
            content={
                "error": "rate limit exceeded"
            },
            headers={
                "X-Request-ID": request_id,
                "Retry-After": "10"
            }
        )


    client_buckets[client_id].append(now)



    response = await call_next(request)


    # Always return request id
    response.headers["X-Request-ID"] = request_id


    return response




# -------------------------------
# Middleware 2: Scoped CORS
# -------------------------------

@app.middleware("http")
async def cors_middleware(
    request: Request,
    call_next
):

    origin = request.headers.get("origin")


    # Handle preflight
    if request.method == "OPTIONS":

        response = Response(
            status_code=200
        )

    else:
        response = await call_next(request)


    # Only allow assigned origin
    if origin == ALLOWED_ORIGIN:

        response.headers[
            "Access-Control-Allow-Origin"
        ] = origin

        response.headers[
            "Access-Control-Allow-Methods"
        ] = "GET, OPTIONS"

        response.headers[
            "Access-Control-Allow-Headers"
        ] = (
            "X-Request-ID, "
            "X-Client-Id, "
            "Content-Type"
        )


    return response




# -------------------------------
# Endpoint
# -------------------------------

@app.get("/ping")
def ping(request: Request):

    return {
        "email": EMAIL,
        "request_id": request.state.request_id
    }
