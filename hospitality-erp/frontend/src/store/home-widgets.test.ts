import { useHomeWidgets } from "./home-widgets";

afterEach(() => {
  useHomeWidgets.setState({
    visible: { glance: true, kpis: true, board: true, charts: true },
  });
});

test("home widgets default to visible", () => {
  expect(useHomeWidgets.getState().visible).toEqual({
    glance: true,
    kpis: true,
    board: true,
    charts: true,
  });
});

test("toggles a widget without affecting the others", () => {
  useHomeWidgets.getState().toggle("kpis");
  expect(useHomeWidgets.getState().visible.kpis).toBe(false);
  expect(useHomeWidgets.getState().visible.glance).toBe(true);
  expect(useHomeWidgets.getState().visible.board).toBe(true);
  expect(useHomeWidgets.getState().visible.charts).toBe(true);
});
