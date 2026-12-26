
// ==================================
// 1. GLOBAL VARIABLES
// ==================================

let cart = [];
let orders = [];


// ==================================
// 2. RESTAURANT DATA - 100
// ==================================

const restaurantNames = [
    "Paradise Biryani", "Mehfil Restaurant", "Bawarchi",
    "Shah Ghouse", "Pista House", "Cafe Bahar",
    "Sarvi Restaurant", "Kritunga", "Dine Hill",
    "Spicy Venue", "Pizza Hub", "Dominos Pizza",
    "Pizza Palace", "Oven Story", "La Pinoz",
    "Burger King", "McDonalds", "Burger Point",
    "KFC", "Subway", "Taj Mahal Restaurant",
    "Minerva Coffee Shop", "Chutneys", "Udipi Upahar",
    "A2B Restaurant", "Sree Kanya", "Hotel Swagath",
    "Blue Fox", "Madhura Restaurant", "Rasoi",
    "Chinese Wok", "Mainland China", "Wok Express",
    "Dragon House", "Noodle Bar", "Wow Momo",
    "Cream Stone", "Naturals Ice Cream", "Frozen Bottle",
    "Belgian Waffle", "Sweet Truth"
];

const categories = [
    "Biryani", "Pizza", "Burger",
    "South Indian", "Chinese", "Desserts"
];

const cities = [
    "Hyderabad", "Vijayawada", "Kadapa",
    "Jammalamadugu", "Proddatur",
    "Bangalore", "Chennai", "Tirupati"
];

const restaurants = [];

for (let i = 0; i < 100; i++) {

    restaurants.push({
        id: i + 1,

        name: restaurantNames[i % restaurantNames.length] +
              (i >= restaurantNames.length ? " " + (i + 1) : ""),

        category: categories[i % categories.length],

        city: cities[i % cities.length],

        rating: (3.5 + Math.random() * 1.5).toFixed(1),

        time: 20 + (i % 25),

        image: `https://loremflickr.com/400/250/food?lock=${i + 1}`,

        menu: [
            { name: "Special Food", price: 180 },
            { name: "Regular Food", price: 120 },
            { name: "Combo Meal", price: 250 }
        ]
    });
}


// ==================================
// 3. DISPLAY RESTAURANTS
// ==================================

const list = document.getElementById("restaurantList");
const count = document.getElementById("count");

function displayRestaurants(data) {

    list.innerHTML = "";

    count.textContent = `Showing ${data.length} Restaurants`;

    data.forEach(restaurant => {

        const card = document.createElement("div");

        card.className = "restaurant-card";

        card.innerHTML = `
            <img src="${restaurant.image}"
                 alt="${restaurant.category}"
                 onerror="this.src='https://placehold.co/400x250?text=Restaurant'">

            <div class="card-content">

                <h3>${restaurant.name}</h3>

                <p>🍴 ${restaurant.category}</p>

                <p>📍 ${restaurant.city}</p>

                <p>⭐ ${restaurant.rating} Rating</p>

                <p>🕒 ${restaurant.time} Minutes</p>

                <button onclick="viewRestaurant(${restaurant.id})">
                    View Menu
                </button>

            </div>
        `;

        list.appendChild(card);
    });
}


// ==================================
// 4. RESTAURANT SEARCH
// ==================================

document.getElementById("search").addEventListener("input", function() {

    const value = this.value.toLowerCase();

    const filtered = restaurants.filter(r =>
        r.name.toLowerCase().includes(value) ||
        r.category.toLowerCase().includes(value) ||
        r.city.toLowerCase().includes(value)
    );

    displayRestaurants(filtered);
});


// ==================================
// 5. FILTER RESTAURANTS
// ==================================

function filterRestaurants(category) {

    const filtered = category === "All"
        ? restaurants
        : restaurants.filter(r => r.category === category);

    displayRestaurants(filtered);
}


// ==================================
// 6. VIEW RESTAURANT MENU
// ==================================

function viewRestaurant(id) {

    const restaurant = restaurants.find(r => r.id === id);

    const menu = restaurant.menu.map((item, index) => `
        <div class="card">
            <p>${item.name} - ₹${item.price}</p>
            <button onclick="addToCart(${JSON.stringify(item.name)}, ${item.price})">
                Add to Cart
            </button>
        </div>
    `).join("");

    const menuWindow = window.open("", "_blank", "width=450,height=550");

    menuWindow.document.write(`
        <html>
        <head><title>${restaurant.name} Menu</title></head>
        <body style="font-family:Arial;padding:20px">
            <h2>${restaurant.name}</h2>
            <p>${restaurant.category} | ${restaurant.city}</p>
            <h3>Available Food Items</h3>
            ${menu}
        </body>
        </html>
    `);
}


// ==================================
// 7. ADD TO CART
// ==================================

function addToCart(name, price) {

    const existing = cart.find(item => item.name === name);

    if (existing) {

        existing.quantity++;

    } else {

        cart.push({
            name: name,
            price: price,
            quantity: 1
        });
    }

    displayCart();
}


// ==================================
// 8. DISPLAY CART
// ==================================

function displayCart() {

    const cartItems = document.getElementById("cartItems");
    const cartTotal = document.getElementById("cartTotal");

    let total = 0;

    document.getElementById("cartCount").textContent =
        cart.reduce((sum, item) => sum + item.quantity, 0);

    if (cart.length === 0) {

        cartItems.textContent = "Your cart is empty.";

        cartTotal.textContent = "Total: ₹0";

        return;
    }

    cartItems.innerHTML = "";

    cart.forEach((item, index) => {

        total += item.price * item.quantity;

        const row = document.createElement("p");

        row.textContent =
            `${item.name} × ${item.quantity} - ₹${item.price * item.quantity}`;

        const remove = document.createElement("button");

        remove.textContent = "Remove";

        remove.onclick = () => removeFromCart(index);

        row.appendChild(remove);

        cartItems.appendChild(row);
    });

    cartTotal.textContent = "Total: ₹" + total;
}


// ==================================
// 9. REMOVE FROM CART
// ==================================

function removeFromCart(index) {

    if (cart[index].quantity > 1) {

        cart[index].quantity--;

    } else {

        cart.splice(index, 1);
    }

    displayCart();
}


// ==================================
// 10. PLACE ORDER
// ==================================

function placeOrder() {

    if (cart.length === 0) {

        alert("Please add food items first!");

        return;
    }

    const total = cart.reduce(
        (sum, item) => sum + item.price * item.quantity, 0
    );

    orders.push({

        id: orders.length + 1,

        items: cart.map(item => ({ ...item })),

        total: total,

        status: "Order Placed"
    });

    cart = [];

    displayCart();

    displayOrders();

    displayAdmin();

    alert("Order placed successfully!");

    showPage("orders");
}


// ==================================
// 11. CUSTOMER ORDER HISTORY
// ==================================

function displayOrders() {

    const orderList = document.getElementById("orderList");

    document.getElementById("orderCount").textContent =
        orders.length;

    if (orders.length === 0) {

        orderList.innerHTML = "<p>No orders yet.</p>";

        return;
    }

    orderList.innerHTML = orders.map(order => `

        <div class="card">

            <h3>Order #${order.id}</h3>

            <p>
                ${order.items.map(item =>
                    item.name + " × " + item.quantity
                ).join(", ")}
            </p>

            <h3>Total: ₹${order.total}</h3>

            <p>Status: ${order.status}</p>

        </div>

    `).join("");
}


// ==================================
// 12. ADMIN DASHBOARD
// ==================================

function displayAdmin() {

    document.getElementById("adminOrders").textContent =
        orders.length;

    document.getElementById("adminOrderList").innerHTML =
        orders.map(order => `

            <div class="card">

                <h3>Admin Order #${order.id}</h3>

                <p>
                    ${order.items.map(item =>
                        item.name + " × " + item.quantity
                    ).join(", ")}
                </p>

                <h3>Total: ₹${order.total}</h3>

                <p>Status: ${order.status}</p>

            </div>

        `).join("");
}


// ==================================
// 13. PAGE NAVIGATION
// ==================================

function showPage(page) {

    document.querySelectorAll(".page").forEach(section => {

        section.style.display = "none";

    });

    document.getElementById(page).style.display = "block";

    if (page === "cart") displayCart();

    if (page === "orders") displayOrders();

    if (page === "admin") displayAdmin();
}


// ==================================
// 14. INITIALIZE PROJECT
// ==================================

displayRestaurants(restaurants);

displayCart();

displayOrders();

displayAdmin();
