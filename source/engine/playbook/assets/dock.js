/* Wildbark menu: the navigation-03 dock, anchored to the top and opening downward.
   Changes from the source: it opens down (controls drop 12px instead of rising),
   the surface turns from Sapwood to Bark as it opens, it shows only after the fold
   (window.WBNav.show), and it folds itself away 1.5s after the pointer leaves. */
gsap.registerPlugin(CustomEase);

function navigation03(root, main = true) {
  if (!root) return () => {};
  if (typeof root.navigation03Cleanup === "function") root.navigation03Cleanup();

  const backdrop = root.querySelector("[data-nav-backdrop]");
  const panel = root.querySelector("[data-nav-panel]");
  const dock = root.querySelector(".dock");
  const surface = root.querySelector("[data-nav-surface]");
  const menuContent = root.querySelector("[data-nav-content]");
  const pageLinks = gsap.utils.toArray("[data-nav-page-word]", root);
  const socialLinks = gsap.utils.toArray("[data-nav-social-word]", root);
  const divider = root.querySelector("[data-nav-divider]");
  const labelTrack = root.querySelector(".label-track");
  const logo = root.querySelector(".logo");
  const toggle = root.querySelector("[data-nav-toggle]");
  const bar = root.querySelector(".bar");
  if (!backdrop || !panel || !dock || !surface || !menuContent || !divider || !labelTrack || !logo || !toggle) return () => {};

  const css = getComputedStyle(root);
  const colour = (v) => css.getPropertyValue(v).trim();
  const SAP = colour("--sap") || "#f0eddd", BARK = colour("--bark") || "#322222";

  const createLinearEase = (stops) => (progress) => {
    const p = Math.min(Math.max(progress, 0), 1);
    for (let i = 1; i < stops.length; i += 1) {
      const [endP, endV] = stops[i];
      if (p > endP) continue;
      const [startP, startV] = stops[i - 1];
      return startV + (endV - startV) * ((p - startP) / (endP - startP));
    }
    return 1;
  };

  const dockEase = CustomEase.create("navigation03DockEase", "0.2,0,0,1");
  const panelOpenEase = createLinearEase([
    [0, 0], [0.0105, 0.005], [0.021, 0.02], [0.047, 0.081], [0.157, 0.467], [0.189, 0.563],
    [0.221, 0.645], [0.253, 0.717], [0.285, 0.778], [0.32, 0.829], [0.358, 0.872], [0.401, 0.909],
    [0.449, 0.938], [0.503, 0.961], [0.565, 0.977], [0.636, 0.987], [0.723, 0.994], [1, 1],
  ]);
  const panelCloseEase = CustomEase.create("navigation03PanelCloseEase", "0.645,0.045,0.355,1");
  const contentFadeEase = CustomEase.create("navigation03ContentEase", "0.25,0.46,0.45,0.94");
  const linkEase = CustomEase.create("navigation03LinkEase", "0.19,1,0.22,1");
  const controlInset = 12;
  const controlDrop = 12; // the source rises 12px; this dock hangs from the top, so it drops

  const controller = new AbortController();
  const { signal } = controller;
  const originalOverflow = document.documentElement.style.overflow;
  const allLinks = [...pageLinks, ...socialLinks];
  const animatedElements = [dock, surface, menuContent, ...allLinks, divider, labelTrack, logo, toggle, bar];
  let activeTimeline = null, resizeFrame = 0, isOpen = false, shut = 0;

  const getGeometry = () => {
    const s = getComputedStyle(root);
    const px = (p) => Number.parseFloat(s.getPropertyValue(p)) || 0;
    const available = window.innerWidth - px("--dock-gutter");
    return {
      closedWidth: Math.min(px("--closed-width"), available),
      openWidth: Math.min(px("--open-width"), available),
      barHeight: px("--bar-height"),
      panelHeight: panel.getBoundingClientRect().height,
    };
  };

  const setState = (open) => {
    isOpen = open;
    root.dataset.open = String(open);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    panel.setAttribute("aria-hidden", String(!open));
    panel.inert = !open;
    document.documentElement.style.overflow = open ? "hidden" : originalOverflow;
  };

  const setClosedVisuals = () => {
    const g = getGeometry();
    gsap.set(dock, { width: g.closedWidth });
    gsap.set(surface, { height: g.barHeight, backgroundColor: SAP });
    gsap.set(bar, { color: BARK });
    gsap.set(toggle, { backgroundColor: BARK, color: SAP });
    gsap.set(menuContent, { autoAlpha: 0 });
    gsap.set(allLinks, { yPercent: 105 });
    gsap.set(divider, { scaleX: 0, transformOrigin: "left center" });
    gsap.set(labelTrack, { y: 0 });
    gsap.set([logo, toggle], { x: 0, y: 0 });
  };

  const setOpenVisuals = () => {
    const g = getGeometry();
    gsap.set(dock, { width: g.openWidth });
    gsap.set(surface, { height: g.panelHeight, backgroundColor: BARK });
    gsap.set(bar, { color: SAP });
    gsap.set(toggle, { backgroundColor: SAP, color: BARK });
    gsap.set(menuContent, { autoAlpha: 1 });
    gsap.set(allLinks, { yPercent: 0 });
    gsap.set(divider, { scaleX: 1, transformOrigin: "left center" });
    gsap.set(labelTrack, { y: "-1em" });
    gsap.set(logo, { x: controlInset, y: controlDrop });
    gsap.set(toggle, { x: -controlInset, y: controlDrop });
  };

  const createOpeningAnimation = () => {
    const g = getGeometry();
    activeTimeline?.kill();
    const tl = gsap.timeline({ paused: true, defaults: { overwrite: "auto" } });
    tl.addLabel("open", 0);
    tl.addLabel("expand", 0.12);
    tl.to(dock, { width: g.openWidth, duration: 0.65, ease: dockEase }, "open");
    tl.to(surface, { backgroundColor: BARK, duration: 0.4, ease: contentFadeEase }, "open");
    tl.to(bar, { color: SAP, duration: 0.4, ease: contentFadeEase }, "open");
    tl.to(toggle, { backgroundColor: SAP, color: BARK, duration: 0.4, ease: contentFadeEase }, "open");
    tl.to(surface, { height: g.panelHeight, duration: 0.65, ease: panelOpenEase }, "expand");
    tl.set(menuContent, { autoAlpha: 1 }, "expand");
    tl.to(labelTrack, { y: "-1em", duration: 0.6, ease: linkEase }, "expand");
    tl.to([logo, toggle], {
      x: (i) => (i === 0 ? controlInset : -controlInset), y: controlDrop, duration: 0.65, ease: panelOpenEase,
    }, "expand");
    tl.to(pageLinks, { yPercent: 0, duration: 1, ease: linkEase, stagger: 0.06 }, "expand+=0.25");
    tl.to(socialLinks, { yPercent: 0, duration: 1, ease: linkEase, stagger: 0.06 }, "expand+=0.31");
    tl.to(divider, { scaleX: 1, duration: 1.2, ease: panelOpenEase }, "expand+=0.31");
    activeTimeline = tl;
    return tl;
  };

  const createClosingAnimation = () => {
    const g = getGeometry();
    activeTimeline?.kill();
    const tl = gsap.timeline({ paused: true, defaults: { overwrite: "auto" } });
    tl.addLabel("close", 0);
    tl.to(menuContent, { autoAlpha: 0, duration: 0.3, ease: contentFadeEase }, "close");
    tl.to(dock, { width: g.closedWidth, duration: 0.52, ease: dockEase }, "close");
    tl.to(surface, { height: g.barHeight, duration: 0.52, ease: panelCloseEase }, "close");
    tl.to(surface, { backgroundColor: SAP, duration: 0.52, ease: panelCloseEase }, "close");
    tl.to(bar, { color: BARK, duration: 0.52, ease: panelCloseEase }, "close");
    tl.to(toggle, { backgroundColor: BARK, color: SAP, duration: 0.52, ease: panelCloseEase }, "close");
    tl.to(labelTrack, { y: 0, duration: 0.6, ease: linkEase }, "close");
    tl.to([logo, toggle], { x: 0, y: 0, duration: 0.52, ease: panelCloseEase }, "close");
    tl.set(allLinks, { yPercent: 105 }, "close+=0.3");
    tl.set(divider, { scaleX: 0 }, "close+=0.3");
    activeTimeline = tl;
    return tl;
  };

  const open = () => { if (isOpen) return; clearTimeout(shut); root.classList.add("shown"); setState(true); createOpeningAnimation().play(0); };
  const close = () => { clearTimeout(shut); if (!isOpen) return; setState(false); createClosingAnimation().play(0); };
  const syncVisuals = () => { activeTimeline?.kill(); activeTimeline = null; if (isOpen) setOpenVisuals(); else setClosedVisuals(); };
  const onResize = () => { cancelAnimationFrame(resizeFrame); resizeFrame = requestAnimationFrame(syncVisuals); };

  toggle.addEventListener("click", () => (isOpen ? close() : open()), { signal });
  backdrop.addEventListener("click", close, { signal });
  window.addEventListener("resize", onResize, { signal });
  window.addEventListener("keydown", (ev) => { if (ev.key === "Escape") close(); }, { signal });
  allLinks.forEach((a) => a.addEventListener("click", close, { signal }));
  dock.addEventListener("mouseleave", () => { clearTimeout(shut); if (isOpen) shut = setTimeout(close, 1500); }, { signal });
  dock.addEventListener("mouseenter", () => clearTimeout(shut), { signal });

  setState(false);
  setClosedVisuals();

  const cleanup = () => {
    controller.abort();
    cancelAnimationFrame(resizeFrame);
    clearTimeout(shut);
    activeTimeline?.kill();
    gsap.killTweensOf(animatedElements);
    gsap.set(animatedElements, { clearProps: "all" });
    document.documentElement.style.overflow = originalOverflow;
    delete root.navigation03Cleanup;
  };
  root.navigation03Cleanup = cleanup;

  if (main) window.WBNav = {
    open, close,
    isOpen: () => isOpen,
    show: (on) => { if (!on && isOpen) return; root.classList.toggle("shown", !!on); },
  };
  return cleanup;
}

// Every dock on the page gets its own controls; the first one is the page's menu (window.WBNav).
(() => {
  document.querySelectorAll("[data-navigation-03]").forEach((root, i) => {
    const cleanup = navigation03(root, i === 0);
    window.addEventListener("pagehide", cleanup, { once: true });
  });
})();
