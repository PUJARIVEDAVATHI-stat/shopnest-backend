# Application entry point: creates FastAPI, allows the two local Angular origins through
# CORS, and mounts Strawberry at /graphql.


from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from strawberry.fastapi import GraphQLRouter

from shopsy_graphql.schema import schema
from auth.context import get_current_user


app = FastAPI()

# Allow requests from the Angular frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Read Authorization from the HTTP request, extract the token only when the header starts
# with Bearer followed by a space, and call auth.context.get_current_user. Return request
# and current_user in a dictionary available to resolvers through info.context. Missing
# authentication is represented as a failure dictionary rather than blocking public login
# mutations.
async def get_context(request: Request):
    authorization = request.headers.get("Authorization")

    token = None

    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]

    current_user = get_current_user(token)

    return {
        "request": request,
        "current_user": current_user
    }


graphql_app = GraphQLRouter(
    schema,
    context_getter=get_context
)

app.include_router(
    graphql_app,
    prefix="/graphql"
)
