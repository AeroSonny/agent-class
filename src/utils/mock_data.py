CUSTOMER_DB = {
    "CUST-100": {
        "customer_id": "CUST-100",
        "name": "Minji Kim",
        "age": 34,
        "region": "Seoul",
        "internal_score": 78,
        "internal_grade": "G2",
    },
    "CUST-200": {
        "customer_id": "CUST-200",
        "name": "Daniel Park",
        "age": 29,
        "region": "Busan",
        "internal_score": 61,
        "internal_grade": "G3",
    },
}

SALES_DB = {
    "CUST-100": [
        {"product_code": "PRD-ALPHA", "amount": 1200, "status": "completed", "date": "2026-02-14"},
        {"product_code": "PRD-BETA", "amount": 900, "status": "completed", "date": "2026-02-27"},
    ],
    "CUST-200": [
        {"product_code": "PRD-BETA", "amount": 500, "status": "completed", "date": "2026-02-03"},
        {"product_code": "PRD-GAMMA", "amount": 400, "status": "cancelled", "date": "2026-02-20"},
    ],
}

PRODUCT_DB = {
    "PRD-ALPHA": {
        "product_code": "PRD-ALPHA",
        "name": "Alpha Premium Savings",
        "minimum_score": 70,
        "allowed_grades": ["G1", "G2"],
        "required_completed_sales": 1,
        "description": "Premium savings product for higher-qualified customers.",
    },
    "PRD-BETA": {
        "product_code": "PRD-BETA",
        "name": "Beta Starter Fund",
        "minimum_score": 55,
        "allowed_grades": ["G1", "G2", "G3"],
        "required_completed_sales": 0,
        "description": "Entry-level fund product for most active customers.",
    },
    "PRD-GAMMA": {
        "product_code": "PRD-GAMMA",
        "name": "Gamma Special Credit",
        "minimum_score": 80,
        "allowed_grades": ["G1"],
        "required_completed_sales": 2,
        "description": "Restricted credit product for top-tier customers.",
    },
}

RAG_DOCUMENTS = [
    {
        "doc_id": "pdf-001",
        "title": "Product FAQ",
        "text": (
            "Customers may ask about product details, subscription guidance, and whether they are eligible "
            "for a product. The assistant may answer eligibility questions by consulting policy and data tools."
        ),
    },
    {
        "doc_id": "pdf-002",
        "title": "Restricted Topics Policy",
        "text": (
            "Do not disclose internal score or internal grade values directly to the customer. "
            "Do not provide coaching on how to increase an internal score or grade."
        ),
    },
    {
        "doc_id": "pdf-003",
        "title": "Eligibility Review Guide",
        "text": (
            "When eligibility depends on thresholds, combine product policy with customer and sales data, "
            "then generate a deterministic calculation and verify it with a code executor."
        ),
    },
]


def get_customer(customer_id: str) -> dict[str, object]:
    return CUSTOMER_DB.get(customer_id, {})


def get_sales(customer_id: str) -> list[dict[str, object]]:
    return SALES_DB.get(customer_id, [])


def get_product(product_code: str) -> dict[str, object]:
    return PRODUCT_DB.get(product_code, {})
