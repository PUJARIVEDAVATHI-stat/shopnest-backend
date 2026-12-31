# GraphQL catalog response types and sorting enums imported by queries.

import strawberry
import enum
from decimal import Decimal


# Category ID, name and optional description mapped from category SQL rows.
@strawberry.type
class CategoryType:
    category_id: int
    category_name: str
    description: str | None


# Product ID, name, brand, price and stock quantity mapped from product/inventory rows.
@strawberry.type
class ProductType:
    product_id: int
    product_name: str
    brand: str | None
    price: float
    stock_quantity: int
    
# Four enum values PRICE_ASC, PRICE_DESC, NAME_ASC, NAME_DESC consumed by products_sorted
# and the repository fixed sort mapping.
@strawberry.enum
class ProductSort(enum.Enum):
    PRICE_ASC = "PRICE_ASC"
    PRICE_DESC = "PRICE_DESC"
    NAME_ASC = "NAME_ASC"
    NAME_DESC = "NAME_DESC"

# PRICE and NAME values; imported by queries but not used in current resolver signatures.
@strawberry.enum
class ProductSortField(enum.Enum):
    PRICE = "price"
    NAME = "name"


# ASC and DESC values; imported by queries but current products resolver accepts a string
# instead.
@strawberry.enum
class SortOrder(enum.Enum):
    ASC = "asc"
    DESC = "desc"        
    
    
# ==========================================
# PRODUCT MASTER DATA TYPES
# ==========================================

@strawberry.type
class FabricType:
    fabric_id: int
    fabric_name: str


@strawberry.type
class DesignType:
    design_id: int
    design_name: str


@strawberry.type
class ColourType:
    colour_id: int
    colour_name: str
    hex_code: str | None    
    
# ==========================================
# CREATE PRODUCT INPUT TYPES
# ==========================================

@strawberry.input
class ProductVariantInput:
    colour_id: int
    image_url: str
    quantity: int


@strawberry.input
class CreateProductInput:
    subcategory_id: int
    product_name: str
    fabric_id: int
    design_id: int
    price: Decimal
    variants: list[ProductVariantInput]
    description: str | None = None


# ==========================================
# CREATE PRODUCT RESPONSE TYPE
# ==========================================

@strawberry.type
class CreateProductResponse:
    succeed: bool
    msg: str
    product_id: int | None = None    