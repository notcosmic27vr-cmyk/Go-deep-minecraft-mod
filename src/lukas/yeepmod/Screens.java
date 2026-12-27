package lukas.yeepmod;

import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

/** What the mod's windows look like. */
final class Screens {
    private interface Maker { Object make(AbstractContainerMenu m, Inventory inv, Component title); }

    static void register() {
        for (MenuType<?> t : Menus.CRAFT) add(t, (m, i, c) -> new Craft((Menus.Craft) m, i, c));
        for (MenuType<?> t : Menus.MACHINE) add(t, (m, i, c) -> new Work((Menus.Work) m, i, c));
        add(Menus.tech, (m, i, c) -> new Tree((Menus.Research) m, i, c));
    }

    /** The list of screens is private to the game, so this goes round the side. */
    private static void add(MenuType<?> type, Maker make) {
        try {
            Method r = null;
            for (Method m : MenuScreens.class.getDeclaredMethods()) if (m.getParameterCount() == 2 && m.getParameterTypes()[0] == MenuType.class && m.getReturnType() == void.class) r = m;
            Class<?> c = r.getParameterTypes()[1];
            Object s = Proxy.newProxyInstance(c.getClassLoader(), new Class<?>[]{c}, (o, m, a) -> {
                if (m.getDeclaringClass() == Object.class) return switch (m.getName()) { case "hashCode" -> System.identityHashCode(o); case "equals" -> o == a[0]; default -> "yeepmod screen"; };
                if (m.isDefault()) return java.lang.invoke.MethodHandles.privateLookupIn(c, java.lang.invoke.MethodHandles.lookup()).unreflectSpecial(m, c).bindTo(o).invokeWithArguments(a);
                return make.make((AbstractContainerMenu) a[0], (Inventory) a[1], (Component) a[2]);
            });
            r.setAccessible(true);
            r.invoke(null, type, s);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    private static final int PANEL = 0xFF46515C, EDGE = 0xFF2B333B, LIGHT = 0xFF66737F, WELL = 0xFF2F3840, TEXT = 0xFFE8ECEF, DIM = 0xFF9AA5AF, GOLD = 0xFFF1C423, RED = 0xFFE06A5A;
    private static final Identifier BRAIN = YeepMod.id("textures/gui/braincell.png"), BOARD = YeepMod.id("textures/gui/research_background.png"), TICK = YeepMod.id("textures/gui/complete.png");

    private static void box(GuiGraphicsExtractor g, int x, int y, int w, int h) {
        g.fill(x, y, x + w, y + h, EDGE);
        g.fill(x + 1, y + 1, x + w - 1, y + h - 1, LIGHT);
        g.fill(x + 2, y + 2, x + w - 1, y + h - 1, PANEL);
    }

    private static void slot(GuiGraphicsExtractor g, int x, int y) {
        g.fill(x - 1, y - 1, x + 17, y + 17, EDGE);
        g.fill(x, y, x + 17, y + 17, LIGHT);
        g.fill(x, y, x + 16, y + 16, WELL);
    }

    private static void arrow(GuiGraphicsExtractor g, int x, int y, int color) {
        g.fill(x, y + 3, x + 12, y + 6, color);
        for (int i = 0; i < 5; i++) g.fill(x + 12 + i, y + i, x + 13 + i, y + 9 - i, color);
    }

    private abstract static class Base<T extends AbstractContainerMenu> extends AbstractContainerScreen<T> {
        Base(T m, Inventory inv, Component title, int w, int h) { super(m, inv, title, w, h); }

        void press(int button) {
            if (menu.clickMenuButton(minecraft.player, button)) minecraft.gameMode.handleInventoryButtonClick(menu.containerId, button);
        }

        @Override
        protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
            g.text(font, title, 8, 6, TEXT, false);
            g.text(font, playerInventoryTitle, 8, 94, DIM, false);
        }
    }

    // ------------------------------------------------------------------ crafting tables

    /** The grid on the left and, beside it, everything this table can make. */
    static final class Craft extends Base<Menus.Craft> {
        private static final int COLS = 5, ROWS = 9, LIST = 180;
        private int scroll;
        private Tech.Recipe ghost;

        Craft(Menus.Craft m, Inventory inv, Component title) { super(m, inv, title, LIST + COLS * 18 + 18, 186); }

        private int over(double mx, double my) {
            int x = (int) Math.floor((mx - leftPos - LIST - 4) / 18), y = (int) Math.floor((my - topPos - 18) / 18), i = (y + scroll) * COLS + x;
            return x >= 0 && x < COLS && y >= 0 && y < ROWS && i < menu.recipes.size() ? i : -1;
        }

        private boolean locked(Tech.Recipe r) {
            Integer n = Tech.GATE.get(r.result());
            return n != null && !Tech.has(menu.tech, n) && !Tech.creative(menu.tech);
        }

        @Override
        public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float t) {
            super.extractBackground(g, mx, my, t);
            box(g, leftPos, topPos, 176, imageHeight);
            box(g, leftPos + LIST - 2, topPos, imageWidth - LIST + 2, imageHeight);
            for (Slot s : menu.slots) slot(g, leftPos + s.x, topPos + s.y);
            Slot out = menu.slots.get(0);
            arrow(g, leftPos + 112, topPos + out.y + 4, menu.needs() >= 0 ? RED : LIGHT);
            if (ghost != null)
                for (int y = 0; y < ghost.h(); y++)
                    for (int x = 0; x < ghost.w(); x++) {
                        Slot s = menu.slots.get(1 + y * menu.w + x);
                        if (ghost.rows()[y][x].isEmpty() || s.hasItem()) continue;
                        g.fakeItem(new ItemStack(Tech.item(ghost.rows()[y][x])), leftPos + s.x, topPos + s.y);
                        g.nextStratum();
                        g.fill(leftPos + s.x, topPos + s.y, leftPos + s.x + 16, topPos + s.y + 16, 0xA02F3840);
                    }
            int x0 = leftPos + LIST + 4, y0 = topPos + 18, hover = over(mx, my), rows = (menu.recipes.size() + COLS - 1) / COLS;
            for (int k = 0; k < COLS * ROWS && k + scroll * COLS < menu.recipes.size(); k++) {
                Tech.Recipe r = menu.recipes.get(k + scroll * COLS);
                int x = x0 + k % COLS * 18, y = y0 + k / COLS * 18;
                g.fill(x, y, x + 17, y + 17, r == ghost ? GOLD : hover == k + scroll * COLS ? LIGHT : WELL);
                g.item(new ItemStack(Tech.item(r.result()), r.count()), x, y);
                g.itemDecorations(font, new ItemStack(Tech.item(r.result()), r.count()), x, y);
                if (locked(r)) { g.nextStratum(); g.fill(x, y, x + 17, y + 17, 0xB02B333B); }
            }
            if (rows > ROWS) {
                int track = ROWS * 18, size = Math.max(12, track * ROWS / rows), at = (track - size) * scroll / (rows - ROWS);
                g.fill(x0 + COLS * 18 + 2, y0, x0 + COLS * 18 + 6, y0 + track, WELL);
                g.fill(x0 + COLS * 18 + 2, y0 + at, x0 + COLS * 18 + 6, y0 + at + size, DIM);
            }
        }

        @Override
        protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
            super.extractLabels(g, mx, my);
            g.text(font, "Recipes", LIST + 5, 6, TEXT, false);
            if (menu.needs() >= 0) {
                g.text(font, "Research", 112, 74, RED, false);
                g.text(font, "needed", 112, 84, RED, false);
            }
        }

        @Override
        public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float t) {
            super.extractRenderState(g, mx, my, t);
            int i = over(mx, my);
            if (i < 0) return;
            Tech.Recipe r = menu.recipes.get(i);
            List<Component> tip = new ArrayList<>();
            tip.add(new ItemStack(Tech.item(r.result())).getHoverName().copy().append(r.count() > 1 ? " x" + r.count() : ""));
            java.util.Map<String, Integer> n = new java.util.LinkedHashMap<>();
            for (String[] row : r.rows()) for (String s : row) if (!s.isEmpty()) n.merge(s, 1, Integer::sum);
            n.forEach((k, c) -> tip.add(Component.literal(c + " ").append(new ItemStack(Tech.item(k)).getHoverName()).withStyle(net.minecraft.ChatFormatting.GRAY)));
            if (locked(r)) tip.add(Component.literal("Research " + Tech.NODES.get(Tech.GATE.get(r.result())).title() + " first").withStyle(net.minecraft.ChatFormatting.RED));
            g.setComponentTooltipForNextFrame(font, tip, mx, my);
        }

        @Override
        public boolean mouseClicked(MouseButtonEvent e, boolean twice) {
            int i = over(e.x(), e.y());
            if (i >= 0) { ghost = menu.recipes.get(i); press(i); return true; }
            return super.mouseClicked(e, twice);
        }

        @Override
        public boolean mouseScrolled(double mx, double my, double dx, double dy) {
            int rows = (menu.recipes.size() + COLS - 1) / COLS;
            if (mx > leftPos + LIST - 2) { scroll = Math.max(0, Math.min(Math.max(0, rows - ROWS), scroll - (int) Math.signum(dy))); return true; }
            return super.mouseScrolled(mx, my, dx, dy);
        }
    }

    // ------------------------------------------------------------------ furnaces and mixing table

    static final class Work extends Base<Menus.Work> {
        Work(Menus.Work m, Inventory inv, Component title) { super(m, inv, title, 176, 186); }

        @Override
        public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float t) {
            super.extractBackground(g, mx, my, t);
            box(g, leftPos, topPos, imageWidth, imageHeight);
            for (Slot s : menu.slots) slot(g, leftPos + s.x, topPos + s.y);
            if (menu.kind == 3) {
                int x = leftPos + 78, y = topPos + 26;
                arrow(g, x, y, LIGHT);
                g.fill(x, y + 3, x + 12 * menu.data.get(3) / Machine.TIME, y + 6, GOLD);
                return;
            }
            for (int i = 0; i < menu.in; i++) {                   // one bar per thing cooking, filling downwards
                int x = leftPos + 12 + i * 18 + 5, y = topPos + 42;
                g.fill(x, y, x + 6, y + 16, WELL);
                g.fill(x, y, x + 6, y + 16 * menu.data.get(3 + i) / Machine.TIME, GOLD);
            }
        }

        @Override
        protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
            super.extractLabels(g, mx, my);
            if (menu.kind == 3) return;
            int heat = menu.data.get(0) > 0 ? menu.data.get(1) : 0;
            g.text(font, "Heat", 12, 83, DIM, false);
            for (int i = 0; i <= menu.kind; i++) g.fill(38 + i * 12, 83, 48 + i * 12, 90, i < heat ? new int[]{0xFFF1C423, 0xFFF08A2C, 0xFF62C6F2}[i] : WELL);
        }

        @Override
        public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float t) {
            super.extractRenderState(g, mx, my, t);
            if (hoveredSlot == null || hoveredSlot.hasItem() || !menu.getCarried().isEmpty()) return;
            int i = menu.slots.indexOf(hoveredSlot), fuel = menu.in + Machine.outs(menu.kind);
            if (menu.kind == 3) { if (i < 3) g.setTooltipForNextFrame(Component.literal("Something to mix"), mx, my); }
            else if (i < menu.in) g.setTooltipForNextFrame(Component.literal("Something to cook"), mx, my);
            else if (i >= fuel && i < fuel + menu.fuel) g.setComponentTooltipForNextFrame(font, tips(menu.kind), mx, my);
        }

        private static List<Component> tips(int kind) {
            List<Component> l = new ArrayList<>(List.of(Component.literal("Fuel"), Component.literal("Wood: heat 1").withStyle(net.minecraft.ChatFormatting.GRAY)));
            if (kind > 0) l.add(Component.literal("Wheat, charcoal: heat 2").withStyle(net.minecraft.ChatFormatting.GRAY));
            if (kind > 1) l.add(Component.literal("Coal: heat 3").withStyle(net.minecraft.ChatFormatting.GRAY));
            return l;
        }
    }

    // ------------------------------------------------------------------ research trees

    static final class Tree extends Base<Menus.Research> {
        private static final int W = 316, H = 226, TOP = 30, BOTTOM = 34, N = 20;
        private static final float SCALE = 180;                    // pixels per metre of the game's board
        private static final String[] TREES = {"main", "colony"}, TITLES = {"Main Research", "Colony"};
        /** The ages on the main tree: where each starts and the colour of its wall, from the game. */
        private static final float[] AGE_Y = {.525f, -.225f, -1.35f, -2.775f, -5.4f};
        private static final int[] AGE = {0xFF91776B, 0xFF707889, 0xFFAF7456, 0xFF87837F}, COLONY = {0xFF87837F};
        private static final String[] AGES = {"Wood Age", "Stone Age", "Bronze Age", "Iron Age"};
        private int tree, selected = -1;
        private float scroll;
        private boolean dragging;

        Tree(Menus.Research m, Inventory inv, Component title) { super(m, inv, title, W, H); }

        private float top() { return .525f; }
        private float bottom() { return tree == 0 ? -4.95f : -.9f; }
        private float max() { return Math.max(0, (top() - bottom()) * SCALE - (H - TOP - BOTTOM)); }
        private int px(Tech.Node n) { return leftPos + W / 2 + Math.round(n.x() * SCALE); }
        private int py(Tech.Node n) { return topPos + TOP + Math.round((top() - n.y()) * SCALE - scroll); }

        private int over(double mx, double my) {
            if (my < topPos + TOP || my >= topPos + H - BOTTOM) return -1;
            for (int i = 0; i < Tech.NODES.size(); i++) {
                Tech.Node n = Tech.NODES.get(i);
                if (n.tree().equals(TREES[tree]) && Math.abs(mx - px(n)) <= N / 2f && Math.abs(my - py(n)) <= N / 2f) return i;
            }
            return -1;
        }

        @Override
        public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float t) {
            super.extractBackground(g, mx, my, t);
            box(g, leftPos, topPos, W, H);
            for (int i = 0; i < 2; i++) {
                int x = leftPos + 8 + i * 92;
                g.fill(x, topPos + 8, x + 88, topPos + 24, i == tree ? GOLD : WELL);
                g.centeredText(font, Component.literal(TITLES[i]).withStyle(s -> s.withoutShadow()), x + 44, topPos + 12, i == tree ? EDGE : DIM);
            }
            String b = Tech.creative(menu.tech) ? "Creative" : String.valueOf(Tech.brain(menu.tech));
            int bx = leftPos + W - 10 - font.width(b);
            g.text(font, b, bx, topPos + 12, TEXT, false);
            g.blit(RenderPipelines.GUI_TEXTURED, BRAIN, bx - 18, topPos + 8, 0f, 0f, 16, 16, 64, 64, 64, 64);

            int x0 = leftPos + 6, x1 = leftPos + W - 6, y0 = topPos + TOP, y1 = topPos + H - BOTTOM;
            g.enableScissor(x0, y0, x1, y1);
            int[] walls = tree == 0 ? AGE : COLONY;
            for (int i = 0; i < walls.length; i++) {
                int a = tree == 0 ? y0 + Math.round((top() - AGE_Y[i]) * SCALE - scroll) : y0, z = tree == 0 ? y0 + Math.round((top() - AGE_Y[i + 1]) * SCALE - scroll) : y1;
                if (z < y0 || a > y1) continue;
                for (int y = a; y < z; y += 32) for (int x = x0; x < x1; x += 32)
                    if (y > y0 - 32 && y < y1) g.blit(RenderPipelines.GUI_TEXTURED, BOARD, x, y, 0f, 0f, Math.min(32, x1 - x), Math.min(32, z - y), 32, 32, shade(walls[i]));
                if (tree == 0) {
                    if (i > 0) g.fill(x0, a - 1, x1, a + 1, EDGE);
                    g.text(font, AGES[i], x0 + 4, a + 5, 0xFFF4EDE6, true);
                }
            }
            for (int i = 0; i < Tech.NODES.size(); i++) {
                Tech.Node n = Tech.NODES.get(i);
                if (!n.tree().equals(TREES[tree])) continue;
                for (int l : n.links()) if (l > i) line(g, n, Tech.NODES.get(l), Tech.has(menu.tech, i) && Tech.has(menu.tech, l) ? 0xFFC9A129 : 0xFF1F1E1C);
            }
            g.nextStratum();
            int hover = over(mx, my);
            for (int i = 0; i < Tech.NODES.size(); i++) {
                Tech.Node n = Tech.NODES.get(i);
                int x = px(n) - N / 2, y = py(n) - N / 2;
                if (!n.tree().equals(TREES[tree]) || y > y1 || y + N < y0) continue;
                boolean has = Tech.has(menu.tech, i), open = Tech.open(menu.tech, i);
                g.fill(x - 1, y - 1, x + N + 1, y + N + 1, i == selected ? 0xFFFFFFFF : has ? GOLD : EDGE);
                g.fill(x, y, x + N, y + N, has ? 0xFF8A6A1C : i == hover ? LIGHT : open ? 0xFF5E5E5E : 0xFF3A3A3A);
                g.item(new ItemStack(Tech.item(n.icon())), x + 2, y + 2);
                if (!has && !open) { g.nextStratum(); g.fill(x, y, x + N, y + N, 0x90202020); }
            }
            g.disableScissor();

            if (max() > 0) {
                int track = y1 - y0, size = Math.max(14, Math.round(track * track / ((top() - bottom()) * SCALE))), at = Math.round((track - size) * scroll / max());
                g.fill(x1 - 3, y0 + at, x1, y0 + at + size, 0xC0F4EDE6);
            }
            // the strip along the bottom: what is picked, and the daily braincells
            int by = topPos + H - BOTTOM + 5;
            if (selected >= 0 && Tech.NODES.get(selected).tree().equals(TREES[tree])) {
                Tech.Node n = Tech.NODES.get(selected);
                g.text(font, n.title(), leftPos + 8, by + 2, TEXT, false);
                g.text(font, status(selected), leftPos + 8, by + 13, Tech.has(menu.tech, selected) ? GOLD : DIM, false);
                if (canBuy(selected)) button(g, leftPos + 130, by, 66, "Research", mx, my, afford(selected));
            } else {
                g.text(font, "Click an item to research it.", leftPos + 8, by + 2, DIM, false);
                g.text(font, "Gather or build to earn more.", leftPos + 8, by + 13, DIM, false);
            }
            button(g, leftPos + W - 104, by, 96, Tech.daily(menu.tech) ? "Daily braincells" : "Come back tomorrow", mx, my, Tech.daily(menu.tech));
        }

        /** The game's wall texture is grey: this is the tint that gives the wall its colour. */
        private static int shade(int c) { return c; }

        private boolean canBuy(int i) { return !Tech.has(menu.tech, i) && Tech.open(menu.tech, i); }
        private boolean afford(int i) { return Tech.creative(menu.tech) || Tech.brain(menu.tech) >= Tech.NODES.get(i).price(); }

        private String status(int i) {
            int p = Tech.NODES.get(i).price();
            return Tech.has(menu.tech, i) ? "Researched" : !Tech.open(menu.tech, i) ? "Locked" : p == 0 ? "Free" : p + " braincells";
        }

        private boolean in(double mx, double my, int x, int y, int w) { return mx >= x && mx < x + w && my >= y && my < y + 22; }

        private void button(GuiGraphicsExtractor g, int x, int y, int w, String s, int mx, int my, boolean on) {
            g.fill(x, y, x + w, y + 22, EDGE);
            g.fill(x + 1, y + 1, x + w - 1, y + 21, !on ? WELL : in(mx, my, x, y, w) ? 0xFFFFDA4D : GOLD);
            int tw = font.width(s);
            g.pose().pushMatrix();
            float k = Math.min(1f, (w - 6f) / tw);
            g.pose().translate(x + w / 2f - tw * k / 2f, y + 11 - 4 * k);
            g.pose().scale(k, k);
            g.text(font, s, 0, 0, on ? EDGE : DIM, false);
            g.pose().popMatrix();
        }

        private void line(GuiGraphicsExtractor g, Tech.Node a, Tech.Node b, int color) {
            float dx = px(b) - px(a), dy = py(b) - py(a);
            g.pose().pushMatrix();
            g.pose().translate(px(a), py(a));
            g.pose().rotate((float) Math.atan2(dy, dx));
            g.fill(0, -1, Math.round((float) Math.sqrt(dx * dx + dy * dy)), 2, color);
            g.pose().popMatrix();
        }

        @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {}

        @Override
        public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float t) {
            super.extractRenderState(g, mx, my, t);
            int i = over(mx, my);
            if (i < 0) return;
            Tech.Node n = Tech.NODES.get(i);
            List<Component> tip = new ArrayList<>(List.of(Component.literal(n.title()),
                    Component.literal(status(i)).withStyle(Tech.has(menu.tech, i) ? net.minecraft.ChatFormatting.GOLD : net.minecraft.ChatFormatting.GRAY)));
            if (n.unlocks().size() > 1) tip.add(Component.literal("Unlocks " + n.unlocks().size() + " blocks").withStyle(net.minecraft.ChatFormatting.DARK_GRAY));
            if (n.unlocks().isEmpty()) tip.add(Component.literal("Go Deep outfit, not in Minecraft").withStyle(net.minecraft.ChatFormatting.DARK_GRAY));
            g.setComponentTooltipForNextFrame(font, tip, mx, my);
        }

        @Override
        public boolean mouseClicked(MouseButtonEvent e, boolean twice) {
            int by = topPos + H - BOTTOM + 5;
            for (int i = 0; i < 2; i++) if (e.x() >= leftPos + 8 + i * 92 && e.x() < leftPos + 96 + i * 92 && e.y() >= topPos + 8 && e.y() < topPos + 24) {
                tree = i;
                scroll = 0;
                selected = -1;
                return true;
            }
            if (selected >= 0 && canBuy(selected) && in(e.x(), e.y(), leftPos + 130, by, 66)) { if (afford(selected)) press(selected); return true; }
            if (in(e.x(), e.y(), leftPos + W - 104, by, 96)) { if (Tech.daily(menu.tech)) press(Menus.Research.DAILY); return true; }
            int n = over(e.x(), e.y());
            if (n >= 0) {
                if (twice && n == selected && canBuy(n) && afford(n)) press(n);
                selected = n;
                return true;
            }
            dragging = e.y() > topPos + TOP && e.y() < topPos + H - BOTTOM && e.x() > leftPos && e.x() < leftPos + W;
            return dragging || super.mouseClicked(e, twice);
        }

        @Override
        public boolean mouseReleased(MouseButtonEvent e) { dragging = false; return super.mouseReleased(e); }

        @Override
        public boolean mouseDragged(MouseButtonEvent e, double dx, double dy) {
            if (!dragging) return super.mouseDragged(e, dx, dy);
            move((float) -dy);
            return true;
        }

        @Override
        public boolean mouseScrolled(double mx, double my, double dx, double dy) { move((float) -dy * 24); return true; }

        private void move(float d) { scroll = Math.max(0, Math.min(max(), scroll + d)); }
    }

    private Screens() {}
}
