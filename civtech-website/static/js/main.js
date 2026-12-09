// Mobile menu, scroll reveal, and secure contact form submission.
(function () {
  var menuButton = document.getElementById("menu-button");
  var mobileMenu = document.getElementById("mobile-menu");
  if (menuButton && mobileMenu) {
    menuButton.addEventListener("click", function () {
      var isHidden = mobileMenu.classList.toggle("hidden");
      menuButton.setAttribute("aria-expanded", String(!isHidden));
    });
    mobileMenu.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        mobileMenu.classList.add("hidden");
        menuButton.setAttribute("aria-expanded", "false");
      });
    });
  }

  var revealItems = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });
    revealItems.forEach(function (item) { observer.observe(item); });
  } else {
    revealItems.forEach(function (item) { item.classList.add("visible"); });
  }


  // Hero slideshow: auto-changes every 4 seconds
  // (GMB/Tech -> Civil -> Real Estate -> back to GMB/Tech).
  // Moving the cursor onto the picture also advances it.
  var slider = document.getElementById("hero-slider");
  if (slider) {
    var slides = slider.querySelectorAll(".hero-slide");
    var dots = slider.querySelectorAll(".hero-dot");
    var current = 0;
    var timer = null;
    function showSlide(index) {
      current = (index + slides.length) % slides.length;
      slides.forEach(function (slide, i) {
        slide.classList.toggle("is-active", i === current);
      });
      dots.forEach(function (dot, i) {
        dot.classList.toggle("is-active", i === current);
      });
    }
    function nextSlide() { showSlide(current + 1); }
    function restartTimer() {
      if (timer) clearInterval(timer);
      timer = setInterval(nextSlide, 4000);
    }
    slider.addEventListener("mouseenter", function () {
      nextSlide();
      restartTimer();
    });
    slider.addEventListener("click", function (event) {
      if (!event.target.classList.contains("hero-dot")) {
        nextSlide();
        restartTimer();
      }
    });
    dots.forEach(function (dot) {
      dot.addEventListener("click", function () {
        showSlide(parseInt(dot.getAttribute("data-slide"), 10));
        restartTimer();
      });
    });
    restartTimer();
  }


  // CEO photo changer: auto every 4 seconds, cursor move / tap also changes.
  var ceoSlider = document.getElementById("ceo-slider");
  if (ceoSlider) {
    var ceoSlides = ceoSlider.querySelectorAll(".ceo-slide");
    var ceoDots = ceoSlider.querySelectorAll(".ceo-dot");
    var ceoCurrent = 0;
    var ceoTimer = null;
    function showCeo(index) {
      ceoCurrent = (index + ceoSlides.length) % ceoSlides.length;
      ceoSlides.forEach(function (slide, i) { slide.classList.toggle("is-active", i === ceoCurrent); });
      ceoDots.forEach(function (dot, i) { dot.classList.toggle("is-active", i === ceoCurrent); });
    }
    function nextCeo() { showCeo(ceoCurrent + 1); }
    function restartCeoTimer() {
      if (ceoTimer) clearInterval(ceoTimer);
      ceoTimer = setInterval(nextCeo, 4000);
    }
    ceoSlider.addEventListener("mouseenter", function () { nextCeo(); restartCeoTimer(); });
    ceoSlider.addEventListener("click", function () { nextCeo(); restartCeoTimer(); });
    ceoSlider.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") { event.preventDefault(); nextCeo(); restartCeoTimer(); }
    });
    restartCeoTimer();
  }

  var form = document.getElementById("contact-form");
  var status = document.getElementById("form-status");
  if (!form || !status) return;

  function showStatus(message, ok) {
    status.textContent = message;
    status.classList.remove("hidden", "bg-green-50", "text-green-800", "bg-red-50", "text-red-800", "bg-amber-50", "text-amber-900");
    status.classList.add(ok ? "bg-green-50" : "bg-red-50", ok ? "text-green-800" : "text-red-800");
  }

  function showFallbackSend(data) {
    var text = "Hello Civtech, I am " + data.name + ".\n" +
      "Phone/WhatsApp: " + data.phone + "\n" +
      "Email: " + data.email + "\n" +
      "Service: " + data.service + "\n\n" + data.message;
    var whatsapp = "https://wa.me/923096608538?text=" + encodeURIComponent(text);
    var gmail = "https://mail.google.com/mail/?view=cm&fs=1&to=" +
      encodeURIComponent("civtechmultiservicescompany@gmail.com") +
      "&su=" + encodeURIComponent("New website inquiry: " + data.service) +
      "&body=" + encodeURIComponent(text);
    status.classList.remove("hidden", "bg-green-50", "text-green-800", "bg-red-50", "text-red-800");
    status.classList.add("bg-amber-50", "text-amber-900");
    status.innerHTML = "Your inquiry is ready. Tap one button to send it to Civtech now:" +
      '<span style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-top:0.6rem">' +
      '<a href="' + whatsapp + '" target="_blank" rel="noopener noreferrer" style="background:#16a34a;color:#fff;font-weight:600;padding:0.55rem 1rem;border-radius:0.5rem;text-decoration:none">Send on WhatsApp</a>' +
      '<a href="' + gmail + '" target="_blank" rel="noopener noreferrer" style="background:#FFD400;color:#000;font-weight:600;padding:0.55rem 1rem;border-radius:0.5rem;text-decoration:none">Send via Gmail</a>' +
      "</span>";
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (!form.reportValidity()) return;

    var button = form.querySelector("button[type='submit']");
    var fields = form.elements;
    var data = {
      name: fields.namedItem("name").value.trim(),
      phone: fields.namedItem("phone").value.trim(),
      email: fields.namedItem("email").value.trim(),
      service: fields.namedItem("service").value,
      message: fields.namedItem("message").value.trim(),
      csrf_token: fields.namedItem("csrf_token").value,
      website: fields.namedItem("website").value
    };

    button.disabled = true;
    button.textContent = "Sending...";

    fetch("/api/contact", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data)
    })
      .then(function (response) {
        return response.json().catch(function () { return {}; }).then(function (body) {
          return { ok: response.ok, status: response.status, body: body };
        });
      })
      .then(function (result) {
        if (result.ok) {
          form.reset();
          showStatus("Thank you. Your inquiry has been received.", true);
        } else if (result.status === 422) {
          showStatus("Please check your details and try again.", false);
        } else {
          // Mail server unavailable (preview link, or Gmail App Password
          // not configured yet): offer one-tap WhatsApp/Gmail sending.
          showFallbackSend(data);
        }
      })
      .catch(function () {
        showFallbackSend(data);
      })
      .finally(function () {
        button.disabled = false;
        button.textContent = "Send Inquiry";
      });
  });
})();
