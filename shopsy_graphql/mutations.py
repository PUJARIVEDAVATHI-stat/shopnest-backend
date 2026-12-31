import strawberry

from dataclasses import asdict
from strawberry.types import Info

from auth.context import require_admin

from services.product_service import create_product

from shopsy_graphql.types import (
    CreateProductInput,
    CreateProductResponse
)


@strawberry.type
class ProductMutation:

    @strawberry.mutation
    def create_product(
        self,
        info: Info,
        input: CreateProductInput
    ) -> CreateProductResponse:

        # Allow only active admins
        require_admin(info)

        # Convert GraphQL variant inputs to dictionaries
        variants = [
            asdict(variant)
            for variant in input.variants
        ]

        # Call our existing product service
        result = create_product(
            subcategory_id=input.subcategory_id,
            product_name=input.product_name,
            fabric_id=input.fabric_id,
            design_id=input.design_id,
            price=input.price,
            description=input.description,
            variants=variants
        )

        if not result["succeed"]:
            return CreateProductResponse(
                succeed=False,
                msg=result.get("msg", "Unable to create product"),
                product_id=None
            )

        return CreateProductResponse(
            succeed=True,
            msg="Product created successfully",
            product_id=result["data"]["product_id"]
        )