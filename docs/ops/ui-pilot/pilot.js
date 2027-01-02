"use strict";
const variants = [
  {name:"Mơ", color:"#f28e45", price:85000, count:12},
  {name:"Hồng", color:"#e48188", price:95000, count:3},
  {name:"Kem", color:"#fffdf4", price:90000, count:0}
];
const get = selector => document.querySelector(selector);
const content = get("#content"), message = get("[role=status]"), mode = get("#mode");
let selected = variants[0], store = false, low = false, timer;
const price = item => item.price.toLocaleString("vi-VN") + " ₫";

function warehouse() {
  const rows = variants.filter(item => !low || item.count < 5);
  content.innerHTML = `
    <button aria-pressed="${low}">Dưới 5 chậu</button>
    <table><caption>Cúc lá nhám · ${rows.length} màu</caption>
    <thead><tr><th>Màu</th><th>Giá bán</th><th>Tồn</th></tr></thead>
    <tbody>${rows.map(item => `<tr><th scope="row"><button>${item.name}</button></th>
      <td>${price(item)}</td><td>${item.count}</td></tr>`).join("")}</tbody></table>`;
  const filter = get("main button");
  filter.onclick = () => {
    low = !low;
    warehouse();
    get("main button").focus();
    message.textContent = get("caption").textContent;
  };
  content.querySelectorAll("tbody button").forEach((button, index) => {
    button.onclick = () => {
      selected = rows[index];
      openView(true);
    };
  });
}

function storefront() {
  content.innerHTML = `<section>
    <svg viewBox="0 0 300 260" aria-hidden="true">
      <path d="M150 210Q140 105 82 174Q110 205 150 190Q210 184 219 140Q157 136 150 190" fill="#316543"/>
      <path d="M150 200V104" stroke="#316543" stroke-width="6"/>
      <g transform="translate(150 95)">
        ${Array.from({length:10}, (_,i) => `<ellipse cy="-36" rx="21" ry="42" transform="rotate(${36*i})"/>`).join("")}
        <circle r="26" fill="#ffcb34" stroke="#713d19" stroke-width="3"/>
      </g>
      <path d="M91 190H209L193 251H107Z" fill="#99401d"/>
    </svg>
    <div><h2>Cúc lá nhám</h2><p>Chọn màu hoa</p>
    <nav aria-label="Màu hoa">${variants.map(item => `<button>${item.name}</button>`).join("")}</nav>
    <p id="details" role="status"></p><button class="action">Quay lại kho</button></div></section>`;
  const buttons = content.querySelectorAll("nav button");
  function select(item) {
    selected = item;
    get("svg g").setAttribute("fill", item.color);
    buttons.forEach((b,i) => b.setAttribute("aria-pressed", variants[i] === item));
    get("#details").textContent = item.name + " · " + price(item) +
      (item.count ? " · Còn " + item.count + " chậu" : " · Hết hàng");
  }
  buttons.forEach((b,i) => b.onclick = () => select(variants[i]));
  select(selected);
  get(".action").onclick = () => openView(false);
}

function openView(next, focus = true) {
  clearTimeout(timer);
  store = next;
  get("#stock").setAttribute("aria-pressed", !store);
  get("#shop").setAttribute("aria-pressed", store);
  get("h1").textContent = store ? "Chọn hoa" : "Tồn kho";
  if (focus) get("h1").focus();
  content.replaceChildren();
  message.textContent = "";
  const render = () => {
    message.textContent = "";
    if (store) storefront();
    else warehouse();
  };
  switch (mode.value) {
    case "slow":
      message.textContent = "Đang tải…";
      timer = setTimeout(render, 1500);
      break;
    case "empty":
      message.textContent = store ? "Chưa có hoa để chọn." : "Kho chưa có sản phẩm.";
      break;
    case "error":
      message.textContent = "Không tải được sản phẩm.";
      content.innerHTML = "<button>Thử lại</button>";
      get("main button").onclick = () => {
        mode.value = "ok";
        openView(store);
      };
      break;
    default: render();
  }
}
mode.onchange = () => openView(store, false);
get("#stock").onclick = () => openView(false);
get("#shop").onclick = () => openView(true);
openView(false, false);
