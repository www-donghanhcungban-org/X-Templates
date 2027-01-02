"use strict";
// Hoạt ảnh chỉ là lớp trình bày: nơi gọi ghi trạng thái cuối vào DOM trước, rồi mới phát.
// Vì vậy huỷ ở bất kỳ lúc nào cũng để lại đúng dữ liệu, focus và ảnh tĩnh.
const motion = (() => {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const running = new Map();

  function cancel(element) {
    running.get(element)?.cancel();
    running.delete(element);
  }

  // Đổi đích: đọc giá trị đang hiển thị trước khi huỷ lượt cũ.
  function current(element, property) {
    return getComputedStyle(element).getPropertyValue(property);
  }

  function play(element, frames) {
    cancel(element);
    if (reduced.matches) return null;
    const token = current(element, "--motion-duration").trim();
    const duration = (parseFloat(token) || 0) * (token.endsWith("ms") ? 1 : 1000);
    const animation = element.animate(frames, {duration, easing: "ease-out"});
    running.set(element, animation);
    animation.onfinish = () => {
      if (running.get(element) === animation) running.delete(element);
    };
    return animation;
  }

  reduced.addEventListener("change", () => {
    if (reduced.matches) [...running.keys()].forEach(cancel);
  });

  return {
    cancel,
    current,
    play,
    enter: element => play(element, [{opacity: 0, transform: "translateY(8px)"}, {opacity: 1, transform: "none"}]),
    active: () => running.size
  };
})();
