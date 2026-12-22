/**
 * Empty-state call to action: bring a section into view and focus its first
 * control, so "Create the first one" lands the user where they can do it.
 */
export function scrollToSection(id: string): void {
  const element = document.getElementById(id);
  if (!element) {
    return;
  }
  element.scrollIntoView({ behavior: "smooth", block: "start" });
  const control = element.querySelector<HTMLElement>("input, select, textarea, button");
  control?.focus({ preventScroll: true });
}
