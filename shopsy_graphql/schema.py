import strawberry

from shopsy_graphql.queries import Query

from auth.mutations import Mutation as AuthMutation

from shopsy_graphql.mutations import ProductMutation


@strawberry.type
class Mutation(AuthMutation, ProductMutation):
    pass


schema = strawberry.Schema(
    query=Query,
    mutation=Mutation
)