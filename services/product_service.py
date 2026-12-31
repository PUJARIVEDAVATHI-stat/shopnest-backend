# Thin service boundary between GraphQL and SQL. Imported repository functions are aliased
# with repo_ to distinguish them from wrappers.

from repositories.product_repository import (
    get_categories as repo_get_categories,
    get_products as repo_get_products,
    get_product_by_id as repo_get_product_by_id,
    get_products_by_category as repo_get_products_by_category,
    get_products_by_subcategory as repo_get_products_by_subcategory,
    search_products as repo_search_products,
    get_products_sorted as repo_get_products_sorted,
    get_product_listing as repo_get_product_listing,
    get_all_fabrics as repo_get_all_fabrics,
    get_all_designs as repo_get_all_designs,
    get_all_colours as repo_get_all_colours,
    create_product as repo_create_product
)

from decimal import Decimal, InvalidOperation


# Forward the supplied arguments unchanged to
# repositories.product_repository.get_categories (imported as repo_get_categories). Return
# its result dictionary without adding validation or transforming rows. Repository
# behavior: Select active categories (ID, name, description), sorted by name. Return
# succeed/data/msg; on error return an empty list and error text.
def get_categories():
    return repo_get_categories()


# Forward the supplied arguments unchanged to repositories.product_repository.get_products
# (imported as repo_get_products). Return its result dictionary without adding validation
# or transforming rows. Repository behavior: Select all product/inventory joined rows
# ordered by product ID; return succeed/data or exception message. No active filter or
# pagination.
def get_products():
    return repo_get_products()


# Forward the supplied arguments unchanged to
# repositories.product_repository.get_product_by_id (imported as repo_get_product_by_id).
# Return its result dictionary without adding validation or transforming rows. Repository
# behavior: Select one product/inventory row by parameterized product ID using fetchone.
# Missing row is returned as successful data=None; resolver handles it.
def get_product_by_id(product_id):
    return repo_get_product_by_id(product_id)


# Forward the supplied arguments unchanged to
# repositories.product_repository.get_products_by_category (imported as
# repo_get_products_by_category). Return its result dictionary without adding validation
# or transforming rows. Repository behavior: Join product, inventory and subcategory;
# filter by subcategory.category_id and order by product ID. Return matching rows.
def get_products_by_category(category_id):
    return repo_get_products_by_category(category_id)


# Forward the supplied arguments unchanged to
# repositories.product_repository.get_products_by_subcategory (imported as
# repo_get_products_by_subcategory). Return its result dictionary without adding
# validation or transforming rows. Repository behavior: Join product and inventory; filter
# product.subcategory_id and order by product ID. Return matching rows.
def get_products_by_subcategory(subcategory_id):
    return repo_get_products_by_subcategory(subcategory_id)


# Forward the supplied arguments unchanged to
# repositories.product_repository.search_products (imported as repo_search_products).
# Return its result dictionary without adding validation or transforming rows. Repository
# behavior: Use case-insensitive LIKE on product name or brand with percent wildcards
# around keyword; order by name. Return matching rows.
def search_products(keyword):
    return repo_search_products(keyword)


# Forward the supplied arguments unchanged to
# repositories.product_repository.get_products_sorted (imported as
# repo_get_products_sorted). Return its result dictionary without adding validation or
# transforming rows. Repository behavior: Map PRICE_ASC, PRICE_DESC, NAME_ASC and
# NAME_DESC to fixed SQL order clauses; fall back to product ID ascending. Return sorted
# product/inventory rows.
def get_products_sorted(sort_by):
    return repo_get_products_sorted(sort_by)


# Forward the supplied arguments unchanged to
# repositories.product_repository.get_product_listing (imported as
# repo_get_product_listing). Return its result dictionary without adding validation or
# transforming rows. Repository behavior: Log request parameters; join product, inventory
# and subcategory. Append optional search, category and subcategory filters with bound
# values. Choose price/name sort from fixed clauses, DESC only when requested, otherwise
# ASC; unknown field defaults to product ID. Compute offset=(page-1)*page_size and bind
# LIMIT/OFFSET. Return rows or log and return generic failure.
def get_product_listing(
    search,
    category_id,
    subcategory_id,
    sort_by,
    sort_order,
    page,
    page_size
):
    return repo_get_product_listing(
        search,
        category_id,
        subcategory_id,
        sort_by,
        sort_order,
        page,
        page_size
    )

# ==========================================
# PRODUCT MASTER DATA SERVICES
# ==========================================

def get_fabrics():
    """
    Retrieve all active fabrics.
    """
    return repo_get_all_fabrics()


def get_designs():
    """
    Retrieve all active designs.
    """
    return repo_get_all_designs()


def get_colours():
    """
    Retrieve all active colours.
    """
    return repo_get_all_colours()    

# ==========================================
# CREATE PRODUCT SERVICE
# ==========================================

def _validation_error(message):
    return {
        "succeed": False,
        "data": None,
        "msg": message
    }


def create_product(
    subcategory_id,
    product_name,
    fabric_id,
    design_id,
    price,
    description,
    variants
):

    # Validate subcategory ID
    if type(subcategory_id) is not int or subcategory_id <= 0:
        return _validation_error("Invalid subcategory ID.")

    # Validate product name
    if not isinstance(product_name, str) or not product_name.strip():
        return _validation_error("Product name is required.")

    product_name = product_name.strip()

    if len(product_name) > 255:
        return _validation_error(
            "Product name cannot exceed 255 characters."
        )

    # Validate fabric ID
    if type(fabric_id) is not int or fabric_id <= 0:
        return _validation_error("Invalid fabric ID.")

    # Validate design ID
    if type(design_id) is not int or design_id <= 0:
        return _validation_error("Invalid design ID.")

    # Validate selling price
    try:
        price = Decimal(str(price))
    except (InvalidOperation, ValueError, TypeError):
        return _validation_error("Invalid selling price.")

    if not price.is_finite():
        return _validation_error("Invalid selling price.")

    if price <= 0:
        return _validation_error(
            "Selling price must be greater than zero."
        )

    if price > Decimal("99999999.99"):
        return _validation_error(
            "Selling price exceeds the supported limit."
        )

    if price.as_tuple().exponent < -2:
        return _validation_error(
            "Selling price cannot exceed two decimal places."
        )

    # Validate description
    if description is not None:
        if not isinstance(description, str):
            return _validation_error("Invalid description.")

        description = description.strip()

    # Validate colour variants
    if not isinstance(variants, list) or not variants:
        return _validation_error(
            "At least one colour variant is required."
        )

    selected_colours = set()
    validated_variants = []

    for variant in variants:

        if not isinstance(variant, dict):
            return _validation_error("Invalid colour variant.")

        colour_id = variant.get("colour_id")
        image_url = variant.get("image_url")
        quantity = variant.get("quantity")

        # Validate colour ID
        if type(colour_id) is not int or colour_id <= 0:
            return _validation_error("Invalid colour ID.")

        # Prevent duplicate colours
        if colour_id in selected_colours:
            return _validation_error(
                "Duplicate colour variants are not allowed."
            )

        selected_colours.add(colour_id)

        # Validate image reference
        if not isinstance(image_url, str) or not image_url.strip():
            return _validation_error(
                "An image is required for every colour variant."
            )

        image_url = image_url.strip()

        if len(image_url) > 500:
            return _validation_error(
                "Image URL cannot exceed 500 characters."
            )

        # Validate stock quantity
        if type(quantity) is not int or quantity < 0:
            return _validation_error(
                "Stock quantity must be a non-negative integer."
            )

        if quantity > 2147483647:
            return _validation_error(
                "Stock quantity exceeds the supported limit."
            )

        validated_variants.append({
            "colour_id": colour_id,
            "image_url": image_url,
            "quantity": quantity
        })

    # Save the validated product
    return repo_create_product(
        subcategory_id=subcategory_id,
        product_name=product_name,
        fabric_id=fabric_id,
        design_id=design_id,
        price=price,
        description=description,
        variants=validated_variants
    )