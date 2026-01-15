from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import supabase

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],   # this allows OPTIONS automatically
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "Backend running"}

@app.get("/test-db")
def test_db():
    result = supabase.table("turfs").select("*").execute()
    return result.data
@app.get("/turfs")
def get_turfs():
    result = supabase.table("turfs").select("*").execute()
    return result.data
from datetime import datetime

@app.get("/turfs-with-price")
def get_turfs_with_price():
    turfs = supabase.table("turfs").select("*").execute().data
    slots = supabase.table("slots").select("*").execute().data

    result = []

    for turf in turfs:
        turf_slots = []
        for slot in slots:
            if slot["turf_id"] == turf["id"]:
                # extract start time (HH:MM)
                start_time = slot["time_slot"].split("-")[0].strip()
                hour = int(start_time.split(":")[0])

                price = turf["price_per_hour"]

                # after 6 PM (18:00)
                if hour >= 18:
                    price += turf["evening_extra_charge"]

                turf_slots.append({
                    "slot_id": slot["id"],
                    "time_slot": slot["time_slot"],
                    "price": price,
                    "is_booked": slot["is_booked"]
                })

        result.append({
            "turf_id": turf["id"],
            "name": turf["name"],
            "location": turf["location"],
            "slots": turf_slots
        })

    return result
@app.post("/book-slot/{slot_id}")
def book_slot(slot_id: str):
    supabase.table("slots") \
        .update({"is_booked": True}) \
        .eq("id", slot_id) \
        .execute()

    return {"status": "Slot booked successfully"}

import razorpay
import os

razorpay_client = razorpay.Client(
    auth=(
        os.getenv("RAZORPAY_KEY_ID"),
        os.getenv("RAZORPAY_KEY_SECRET")
    )
)

@app.post("/create-payment-order/{slot_id}")
def create_payment_order(slot_id: str):
    # fetch slot
    slot = supabase.table("slots").select("*").eq("id", slot_id).execute().data[0]
    turf = supabase.table("turfs").select("*").eq("id", slot["turf_id"]).execute().data[0]

    # calculate price
    hour = int(str(slot["start_time"])[:2])
    amount = turf["price_per_hour"]

    if hour >= 18:
        amount += turf["evening_extra_charge"]

    # Razorpay expects amount in paise
    order = razorpay_client.order.create({
        "amount": amount * 100,
        "currency": "INR",
        "payment_capture": 1
    })

    return {
        "order_id": order["id"],
        "amount": amount,
        "currency": "INR"
    }
from datetime import date, timedelta

@app.get("/weekly-turfs")
def get_weekly_turfs():
    turfs = supabase.table("turfs").select("*").execute().data
    slots = supabase.table("slots").select("*").execute().data

    today = date.today()
    week_dates = [today + timedelta(days=i) for i in range(7)]

    response = []

    for turf in turfs:
        week_data = []

        for d in week_dates:
            day_slots = []

            for slot in slots:
                if (
                    slot["turf_id"] == turf["id"]
                    and slot["slot_date"] == str(d)
                ):
                    hour = int(str(slot["start_time"])[:2])
                    price = turf["price_per_hour"]

                    if hour >= 18:
                        price += turf["evening_extra_charge"]

                    day_slots.append({
                        "slot_id": slot["id"],
                        "time": f'{slot["start_time"]} - {slot["end_time"]}',
                        "price": price,
                        "is_booked": slot["is_booked"]
                    })

            week_data.append({
                "date": d.strftime("%d-%m-%Y"),
                "day": d.strftime("%A"),
                "slots": day_slots
            })

        response.append({
    "turf_id": turf["id"],
    "name": turf["name"],
    "location": turf["location"],
    "image_url": turf.get("image_url"),
    "latitude": turf.get("latitude"),
    "longitude": turf.get("longitude"),
    "week": week_data
})


    return response
from datetime import datetime

@app.get("/turfs-by-date")
def get_turfs_by_date(selected_date: str):
    # selected_date format: YYYY-MM-DD
    date_obj = datetime.strptime(selected_date, "%Y-%m-%d").date()
    day_name = date_obj.strftime("%A")

    turfs = supabase.table("turfs").select("*").execute().data
    response = []

    for turf in turfs:
        # check if slots already exist
        existing_slots = supabase.table("slots") \
            .select("*") \
            .eq("turf_id", turf["id"]) \
            .eq("slot_date", selected_date) \
            .execute().data

        # if no slots → auto create (07:00 to 24:00)
        if not existing_slots:
            new_slots = []
            for hour in range(7, 23):
                new_slots.append({
                    "turf_id": turf["id"],
                    "slot_date": selected_date,
                    "day_name": day_name,
                    "start_time": f"{hour:02d}:00",
                    "end_time": f"{hour+1:02d}:00",
                    "is_booked": False
                })

            supabase.table("slots").insert(new_slots).execute()
            existing_slots = new_slots

        slot_list = []
        for slot in existing_slots:
            hour = int(str(slot["start_time"])[:2])
            price = turf["price_per_hour"]

            if hour >= 18:
                price += turf["evening_extra_charge"]

            slot_list.append({
                "slot_id": slot.get("id"),
                "time": f'{slot["start_time"]} - {slot["end_time"]}',
                "price": price,
                "is_booked": slot["is_booked"]
            })

        response.append({
            "turf_id": turf["id"],
            "name": turf["name"],
            "location": turf["location"],
            "image_url": turf.get("image_url"),
            "latitude": turf.get("latitude"),
            "longitude": turf.get("longitude"),
            "slots": slot_list
        })

    return response


