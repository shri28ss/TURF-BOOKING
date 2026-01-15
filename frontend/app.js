const BACKEND_URL = "http://127.0.0.1:8000";

let selectedMonth = "2026-01";
let selectedDate = "2026-01-01";
let turfsData = [];

async function loadByDate(date) {
  const res = await fetch(`${BACKEND_URL}/turfs-by-date?selected_date=${date}`);
  turfsData = await res.json();
  render();
}

function render() {
  const container = document.getElementById("turfs");
  container.innerHTML = "";

  turfsData.forEach(turf => {
    const turfDiv = document.createElement("div");
    turfDiv.style.marginBottom = "40px";

    turfDiv.innerHTML = `
      <h2>${turf.name}</h2>
      <p><b>Location:</b> ${turf.location}</p>

      ${turf.image_url ? `<img src="${turf.image_url}" width="300"/>` : ""}

      ${turf.latitude && turf.longitude ? `
        <iframe width="300" height="200"
          src="https://www.google.com/maps?q=${turf.latitude},${turf.longitude}&output=embed">
        </iframe>` : ""}

      <table border="1" cellpadding="8">
        <tr>
          <th>Time</th>
          <th>Price</th>
          <th>Action</th>
        </tr>
        ${turf.slots.map(slot => `
          <tr>
            <td>${slot.time}</td>
            <td>₹${slot.price}</td>
            <td>
              ${slot.is_booked
                ? "Booked"
                : `<button onclick="startPayment('${slot.slot_id}')">Book</button>`}
            </td>
          </tr>
        `).join("")}
      </table>
    `;

    container.appendChild(turfDiv);
  });
}

function buildCalendar() {
  const calendar = document.getElementById("calendar");
  calendar.innerHTML = "";

  const [year, month] = selectedMonth.split("-").map(Number);
  const daysInMonth = new Date(year, month, 0).getDate();

  for (let day = 1; day <= daysInMonth; day++) {
    const d = `${selectedMonth}-${String(day).padStart(2, "0")}`;
    const btn = document.createElement("button");
    btn.innerText = day;
    btn.onclick = () => {
      selectedDate = d;
      loadByDate(d);
    };
    calendar.appendChild(btn);
  }
}

async function startPayment(slotId) {
  const res = await fetch(`${BACKEND_URL}/create-payment-order/${slotId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" }
  });

  const data = await res.json();

  const options = {
    key: "rzp_test_S3uxYgyjjN483r",
    amount: data.amount * 100,
    currency: "INR",
    name: "Turf Booking",
    order_id: data.order_id,
    handler: async function () {
      await fetch(`${BACKEND_URL}/book-slot/${slotId}`, { method: "POST" });
      alert("Booking successful!");
      loadByDate(selectedDate);
    }
  };

  new Razorpay(options).open();
}

document.getElementById("month").onchange = (e) => {
  selectedMonth = e.target.value;
  buildCalendar();
};

buildCalendar();
loadByDate(selectedDate);
