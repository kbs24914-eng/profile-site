const yearEl = document.getElementById("year");
if (yearEl) yearEl.textContent = new Date().getFullYear();

const nav = document.getElementById("nav");
window.addEventListener("scroll", () => {
  nav?.classList.toggle("scrolled", window.scrollY > 40);
});

const navToggle = document.getElementById("navToggle");
const navLinks = document.getElementById("navLinks");
navToggle?.addEventListener("click", () => {
  navLinks?.classList.toggle("open");
});
navLinks?.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => navLinks.classList.remove("open"));
});

const secretToggle = document.getElementById("secretToggle");
const secretContent = document.getElementById("secretContent");
secretToggle?.addEventListener("click", () => {
  const open = secretContent.hidden;
  secretContent.hidden = !open;
  secretToggle.setAttribute("aria-expanded", String(open));
  secretToggle.textContent = open ? "🔓 비밀 접기" : "🔒 공공연한 비밀 보기";
});

async function copyPageLink() {
  const url = window.location.href;
  const status = document.getElementById("shareStatus");
  try {
    await navigator.clipboard.writeText(url);
    if (status) {
      status.textContent = "링크가 복사됐어요! 카톡·문자로 붙여넣기 하세요.";
      setTimeout(() => { status.textContent = ""; }, 4000);
    }
  } catch {
    if (status) {
      status.textContent = "복사 실패 — 주소창 URL을 직접 복사해 주세요.";
    }
  }
}

document.getElementById("copyLinkBtn")?.addEventListener("click", copyPageLink);
document.getElementById("copyLinkBtn2")?.addEventListener("click", copyPageLink);

const lightbox = document.getElementById("lightbox");
const lightboxImg = document.getElementById("lightboxImg");
const lightboxClose = document.getElementById("lightboxClose");

document.querySelectorAll(".memory-thumb").forEach((btn) => {
  btn.addEventListener("click", () => {
    const src = btn.dataset.full;
    const img = btn.querySelector("img");
    if (!lightbox || !lightboxImg || !src) return;
    lightboxImg.src = src;
    lightboxImg.alt = img?.alt || "추억 사진";
    lightboxImg.className = img?.classList.contains("img-rotate") ? "img-rotate" : "";
    lightbox.showModal();
  });
});

lightboxClose?.addEventListener("click", () => lightbox?.close());
lightbox?.addEventListener("click", (e) => {
  if (e.target === lightbox) lightbox.close();
});
lightbox?.addEventListener("cancel", () => lightbox.close());
