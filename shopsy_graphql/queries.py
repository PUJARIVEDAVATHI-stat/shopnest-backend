# GraphQL read resolvers. Category is public; all product resolvers require authenticated
# context. Converts SQL tuples to Strawberry types.

import strawberry
from strawberry.types import Info

from auth.context import require_authenticated_user

from services.product_service import (
    get_categories,
    get_products,
    get_product_by_id,
    get_products_by_category,
    get_products_by_subcategory,
    search_products,
    get_products_sorted,
    get_product_listing,
    get_fabrics,
    get_designs,
    get_colours
)

from shopsy_graphql.types import (
    CategoryType,
    ProductType,
    ProductSort,
    ProductSortField,
    SortOrder,
    FabricType,
    DesignType,
    ColourType
)



@strawberry.type
class Query:

    # Call services.product_service.get_categories without an authentication guard. Return
    # [] on failure or map each row to CategoryType.
    @strawberry.field
    def categories(self) -> list[CategoryType]:

        result = get_categories()

        if not result["succeed"]:
            return []

        return [
            CategoryType(
                category_id=row[0],
                category_name=row[1],
                description=row[2]
            )
            for row in result["data"]
        ]

    # Call auth.context.require_authenticated_user, validate page>=1, page size 1..100,
    # nonblank search up to 100 characters and positive optional IDs. Forward filters,
    # sort and pagination to product_service.get_product_listing. Raise on failure; map
    # each five-column row to ProductType.
    @strawberry.field
    def products(
        self,
        info: Info,
        search: str | None = None,
        category_id: int | None = None,
        subcategory_id: int | None = None,
        sort_by: str = "product_id",
        sort_order: str = "asc",
        page: int = 1,
        page_size: int = 10
    ) -> list[ProductType]:
        
        require_authenticated_user(info)

        if page < 1:
            raise ValueError("Page must be greater than or equal to 1")

        if page_size < 1:
            raise ValueError("Page size must be greater than or equal to 1")

        if page_size > 100:
            raise ValueError("Page size cannot exceed 100")
        
        if search is not None:
            search = search.strip()

            if not search:
                raise ValueError("Search cannot be empty")

            if len(search) > 100:
                raise ValueError("Search cannot exceed 100 characters")

        if category_id is not None and category_id < 1:
            raise ValueError("Category ID must be greater than or equal to 1")

        if subcategory_id is not None and subcategory_id < 1:
            raise ValueError("Subcategory ID must be greater than or equal to 1")

        result = get_product_listing(
            search,
            category_id,
            subcategory_id,
            sort_by if sort_by else None,
            sort_order,
            page,
            page_size
        )

        if not result["succeed"]:
            raise Exception(result.get("message", "Unable to fetch products"))

        return [
            ProductType(
                product_id=row[0],
                product_name=row[1],
                brand=row[2],
                price=row[3],
                stock_quantity=row[4]
            )
            for row in result["data"]
]
   
    # Require authentication and call product_service.get_product_by_id. Return None on
    # failure or missing row, otherwise construct ProductType.
    @strawberry.field
    def product(self, info: Info,product_id: int) -> ProductType | None:
        
        require_authenticated_user(info)

        result = get_product_by_id(product_id)

        if not result["succeed"]:
            return None

        if result["data"] is None:
            return None

        row = result["data"]

        return ProductType(
            product_id=row[0],
            product_name=row[1],
            brand=row[2],
            price=row[3],
            stock_quantity=row[4]
        )    
   
    # Require authentication, call product_service.get_products_by_category with category
    # ID, return [] on failure or map rows to ProductType.
    @strawberry.field
    def products_by_category(self,info: Info, category_id: int) -> list[ProductType]:
        require_authenticated_user(info)

        result = get_products_by_category(category_id)

        if not result["succeed"]:
            return []

        return [
            ProductType(
                product_id=row[0],
                product_name=row[1],
                brand=row[2],
                price=row[3],
                stock_quantity=row[4]
            )
            for row in result["data"]
        ]     
    # Require authentication, call product_service.get_products_by_subcategory with
    # subcategory ID, return [] on failure or map rows to ProductType.
    @strawberry.field
    def products_by_subcategory(
        self,
        info: Info,
        subcategory_id: int
    ) -> list[ProductType]:
        require_authenticated_user(info)

        result = get_products_by_subcategory(subcategory_id)

        if not result["succeed"]:
            return []

        return [
            ProductType(
                product_id=row[0],
                product_name=row[1],
                brand=row[2],
                price=row[3],
                stock_quantity=row[4]
            )
            for row in result["data"]
        ]       
    # Require authentication, pass keyword to product_service.search_products, return []
    # on failure or map rows to ProductType. Unlike products, this resolver does not
    # validate keyword length.
    @strawberry.field
    def search_products(
        self,
        info: Info,
        keyword: str
    ) -> list[ProductType]:
        require_authenticated_user(info)

        result = search_products(keyword)

        if not result["succeed"]:
            return []

        return [
            ProductType(
                product_id=row[0],
                product_name=row[1],
                brand=row[2],
                price=row[3],
                stock_quantity=row[4]
            )
            for row in result["data"]
        ]        
    # Require authentication, pass ProductSort.value to
    # product_service.get_products_sorted, return [] on failure or map rows to
    # ProductType.
    @strawberry.field
    def products_sorted(
        self,
        info: Info,
        sort_by: ProductSort
    ) -> list[ProductType]:
        require_authenticated_user(info)

        result = get_products_sorted(sort_by.value)

        if not result["succeed"]:
            return []

        return [
            ProductType(
                product_id=row[0],
                product_name=row[1],
                brand=row[2],
                price=row[3],
                stock_quantity=row[4]
            )
            for row in result["data"]
        ]   
        
        # ==========================================
    # PRODUCT MASTER DATA QUERIES
    # ==========================================

    @strawberry.field
    def get_fabrics(self) -> list[FabricType]:

        result = get_fabrics()

        if not result["succeed"]:
            raise Exception("Unable to fetch fabrics")

        return [
            FabricType(
                fabric_id=row[0],
                fabric_name=row[1]
            )
            for row in result["data"]
        ]


    @strawberry.field
    def get_designs(self) -> list[DesignType]:

        result = get_designs()

        if not result["succeed"]:
            raise Exception("Unable to fetch designs")

        return [
            DesignType(
                design_id=row[0],
                design_name=row[1]
            )
            for row in result["data"]
        ]


    @strawberry.field
    def get_colours(self) -> list[ColourType]:

        result = get_colours()

        if not result["succeed"]:
            raise Exception("Unable to fetch colours")

        return [
            ColourType(
                colour_id=row[0],
                colour_name=row[1],
                hex_code=row[2]
            )
            for row in result["data"]
        ]         