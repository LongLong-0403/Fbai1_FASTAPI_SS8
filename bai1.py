from fastapi import FastAPI, HTTPException, status, Query, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import date

app = FastAPI()

carriers = [
    {
        "id": 1,
        "code": "GHN",
        "name": "Giao Hang Nhanh",
        "max_weight_capacity": 5000,
        "status": "ACTIVE"
    },
    {
        "id": 2,
        "code": "GHTK",
        "name": "Giao Hang Tiet Kiem",
        "max_weight_capacity": 3000,
        "status": "ACTIVE"
    },
    {
        "id": 3,
        "code": "VTP",
        "name": "Viettel Post",
        "max_weight_capacity": 10000,
        "status": "SUSPENDED"
    }
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class Carrier(BaseModel):
    code: str = Field(..., min_length=1)
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"]


class Shipment(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: date
    shift: Literal["MORNING", "AFTERNOON", "NIGHT"]


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "message": "Validation Error",
            "errors": exc.errors()
        }
    )


@app.post("/carriers", status_code=status.HTTP_201_CREATED)
async def create_carrier(carrier: Carrier):

    # kiểm tra code unique
    for item in carriers:
        if item["code"].lower() == carrier.code.lower():
            raise HTTPException(
                status_code=400,
                detail="Carrier code already exists"
            )

    new_carrier = carrier.model_dump()
    new_carrier["id"] = len(carriers) + 1

    carriers.append(new_carrier)

    return {
        "message": "Carrier created successfully",
        "data": new_carrier
    }


@app.get("/carriers")
async def get_carriers(
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        min_weight: Optional[int] = None
):

    result = carriers

    if keyword:
        keyword = keyword.lower()
        result = [
            c for c in result
            if keyword in c["code"].lower()
            or keyword in c["name"].lower()
        ]

    if status:
        result = [
            c for c in result
            if c["status"] == status
        ]

    if min_weight:
        result = [
            c for c in result
            if c["max_weight_capacity"] >= min_weight
        ]

    return {
        "count": len(result),
        "data": result
    }


@app.get("/carriers/{carrier_id}")
async def get_carrier(carrier_id: int):

    for carrier in carriers:
        if carrier["id"] == carrier_id:
            return carrier

    raise HTTPException(
        status_code=404,
        detail="Carrier not found"
    )


@app.put("/carriers/{carrier_id}")
async def update_carrier(carrier_id: int, carrier: Carrier):

    for index, item in enumerate(carriers):

        if item["id"] == carrier_id:

            # kiểm tra unique code
            for other in carriers:
                if other["id"] != carrier_id and other["code"].lower() == carrier.code.lower():
                    raise HTTPException(
                        status_code=400,
                        detail="Carrier code already exists"
                    )

            updated = carrier.model_dump()
            updated["id"] = carrier_id

            carriers[index] = updated

            return {
                "message": "Carrier updated successfully",
                "data": updated
            }

    raise HTTPException(
        status_code=404,
        detail="Carrier not found"
    )
@app.delete("/carriers/{carrier_id}")
async def delete_carrier(carrier_id: int):

    for carrier in carriers:

        if carrier["id"] == carrier_id:
            carriers.remove(carrier)

            return {
                "message": "Carrier deleted successfully"
            }

    raise HTTPException(
        status_code=404,
        detail="Carrier not found"
    )
@app.post("/shipments", status_code=status.HTTP_201_CREATED)
async def create_shipment(shipment: Shipment):

    carrier = None

    for item in carriers:
        if item["id"] == shipment.carrier_id:
            carrier = item
            break
    if carrier is None:
        raise HTTPException(
            status_code=404,
            detail="Carrier not found"
        )
    if carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=400,
            detail="Carrier is not active"
        )
    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=400,
            detail="Shipment exceeds carrier capacity"
        )
    for item in shipments:

        if (
            item["carrier_id"] == shipment.carrier_id
            and item["dispatch_date"] == str(shipment.dispatch_date)
            and item["shift"] == shipment.shift
        ):
            raise HTTPException(
                status_code=400,
                detail="Carrier already has shipment in this shift"
            )

    new_shipment = shipment.model_dump()
    new_shipment["dispatch_date"] = str(new_shipment["dispatch_date"])
    new_shipment["id"] = len(shipments) + 1

    shipments.append(new_shipment)

    return {
        "message": "Shipment created successfully",
        "data": new_shipment
    }

@app.get("/shipments")
async def get_shipments():

    return {
        "count": len(shipments),
        "data": shipments
    }