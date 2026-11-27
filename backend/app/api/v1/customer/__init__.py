from fastapi import APIRouter

from app.api.v1.customer.bookings import router as bookings_router

customer_router = APIRouter()

customer_router.include_router(bookings_router)
