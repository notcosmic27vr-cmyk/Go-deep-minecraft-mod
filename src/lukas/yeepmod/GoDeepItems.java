package lukas.yeepmod;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Predicate;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.arrow.AbstractArrow;
import net.minecraft.world.entity.projectile.arrow.Arrow;
import net.minecraft.world.entity.projectile.throwableitemprojectile.Snowball;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.ArrowItem;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemUseAnimation;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.ToolMaterial;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.item.equipment.ArmorMaterials;
import net.minecraft.world.item.equipment.ArmorType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** Go Deep's items (godeep_items.txt: id|stacks|durability), with the durability they have in the game. */
final class GoDeepItems {
    static final List<Item> TAB = new ArrayList<>();
    private static final ToolMaterial WOOD = mat(BlockTags.INCORRECT_FOR_WOODEN_TOOL, 128, 2.5f, 0, ItemTags.WOODEN_TOOL_MATERIALS),
            STONE = mat(BlockTags.INCORRECT_FOR_STONE_TOOL, 256, 4.5f, 1, ItemTags.STONE_TOOL_MATERIALS),
            BRONZE = mat(BlockTags.INCORRECT_FOR_IRON_TOOL, 512, 6.5f, 2, ItemTags.COPPER_TOOL_MATERIALS),
            IRON = mat(BlockTags.INCORRECT_FOR_DIAMOND_TOOL, 1024, 9f, 3, ItemTags.IRON_TOOL_MATERIALS);

    private static ToolMaterial mat(net.minecraft.tags.TagKey<net.minecraft.world.level.block.Block> no, int dur, float speed, float dmg, net.minecraft.tags.TagKey<Item> fix) {
        return new ToolMaterial(no, dur, speed, dmg, 14, fix);
    }

    static void register() {
        try (var in = new BufferedReader(new InputStreamReader(GoDeepItems.class.getResourceAsStream("/godeep_items.txt"), StandardCharsets.UTF_8))) {
            for (String l; (l = in.readLine()) != null; ) {
                String[] f = l.split("\\|");
                if (f.length < 3) continue;
                ResourceKey<Item> k = ResourceKey.create(Registries.ITEM, YeepMod.id(f[0]));
                Item.Properties p = new Item.Properties().setId(k);
                int dur = Integer.parseInt(f[2]);
                Item i = make(f[0].substring("gd_item_".length()), p, dur, f[1].equals("1"));
                TAB.add(Registry.register(BuiltInRegistries.ITEM, k, i));
            }
        } catch (IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
        try {                                    // made the same way as the mod's other tabs
            var tab = YeepMod.class.getDeclaredMethod("tab", String.class, String.class, Item.class, List.class, boolean.class);
            tab.setAccessible(true);
            tab.invoke(null, "godeep_items", "itemGroup.yeepmod.godeep_items", Crates.item("gd_item_pickaxe_iron"), TAB, false);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    private static ToolMaterial of(String n) { return n.contains("iron") ? IRON : n.contains("bronze") ? BRONZE : n.contains("stone") ? STONE : WOOD; }

    private static Item make(String n, Item.Properties p, int dur, boolean stacks) {
        ToolMaterial m = of(n);
        // the tool helpers set their material's durability, so the game's own number goes on last
        if (n.startsWith("pickaxe")) return new Item(p.pickaxe(m, 1, -2.8f).durability(dur));
        if (n.startsWith("axe")) return new AxeItem(m, 5.5f, -3f, p) ;
        if (n.startsWith("sword")) return new Item(p.sword(m, 3, -2.4f).durability(dur));
        if (n.startsWith("spear")) return new Item((m == WOOD ? p.spear(m, .65f, .7f, .75f, 5, 14, 10, 5.1f, 15, 4.6f)
                : m == STONE ? p.spear(m, .75f, .82f, .7f, 4.5f, 13, 9, 5.1f, 13.75f, 4.6f) : p.spear(m, .85f, .82f, .65f, 4, 12, 8.25f, 5.1f, 12.5f, 4.6f)).durability(dur));
        if (n.startsWith("crafting_hammer")) return new Item(p.stacksTo(1)) {
            @Override
            public InteractionResult use(Level level, Player who, InteractionHand hand) {
                if (!level.isClientSide()) Menus.craft(who, Math.min(4, n.charAt(n.length() - 1) - '0'), Component.translatable(getDescriptionId()), p2 -> p2.isHolding(this));
                return InteractionResult.SUCCESS;
            }
        };
        switch (n) {
            case "keycard_green": return new Item(p.durability(dur));
            case "tag_flag": return new Item(p.stacksTo(1)) {       // tag: whoever you hit has the flag now
                @Override
                public void hurtEnemy(ItemStack s, LivingEntity hit, LivingEntity by) {
                    if (hit instanceof Player them && by.level() instanceof ServerLevel w && !s.isEmpty()) {
                        Crates.give(them, s.split(1));
                        w.playSound(null, them.blockPosition(), SoundEvents.NOTE_BLOCK_BELL.value(), SoundSource.PLAYERS, 1f, 1.2f);
                        them.sendOverlayMessage(Component.literal("You're it!"));
                    }
                }
            };
            case "handheld_radio": return new Item(p.stacksTo(1)) {
                @Override
                public InteractionResult use(Level level, Player who, InteractionHand hand) {
                    if (!level.isClientSide()) level.playSound(null, who.blockPosition(), SoundEvents.NOTE_BLOCK_SNARE.value(), SoundSource.PLAYERS, .6f, 1.9f);
                    return InteractionResult.SUCCESS;
                }
            };
            case "hoe_bronze": return new HoeItem(mat(BlockTags.INCORRECT_FOR_IRON_TOOL, dur, 6.5f, 2, ItemTags.COPPER_TOOL_MATERIALS), -2, -1, p);
            case "club_wooden": return new Item(p.sword(WOOD, 4, -2.8f).durability(dur));
            case "sledge_hammer": return new Item(p.pickaxe(IRON, 5, -3.3f).durability(dur));
            case "arrow_stone": return new Shaft(p, 2, 0);
            case "arrow_iron": return new Shaft(p, 3, 0);
            case "arrow_bomb": return new Shaft(p, 1, 1);
            case "arrow_grappling": return new Shaft(p, 1, 2);
            case "bow": return new BowItem(p.durability(dur));
            case "crossbow": return new CrossbowItem(p.durability(dur));
            case "musket": return new Gun(p.durability(dur), "gd_item_musketball", 14, 30);
            case "assault_rifle": return new Gun(p.durability(dur), "gd_item_rifle_round", 5, 2);
            case "assault_rifle_magazine": return new Item(p.stacksTo(16)) {
                @Override
                public InteractionResult use(Level level, Player who, InteractionHand hand) {
                    if (!level.isClientSide()) {
                        who.getItemInHand(hand).consume(1, who);
                        Crates.give(who, new ItemStack(Crates.item("gd_item_rifle_round"), 30));
                    }
                    return InteractionResult.SUCCESS;
                }
            };
            case "explosive_grenade": return new Bomb(p.stacksTo(16), 40, 2.6f, true, 1.1f);
            case "explosive_keg": return new Bomb(p.stacksTo(4), 80, 4.5f, true, .35f);
            case "boomshroom_bomb": return new Bomb(p.stacksTo(16), 0, 2.4f, false, 1.1f);
            case "bucket_bronze": return new BucketItem(Fluids.WATER, p.stacksTo(1).craftRemainder(Items.BUCKET));
            case "marshmallow": return new Item(p.food(new FoodProperties.Builder().nutrition(3).saturationModifier(.4f).alwaysEdible().build()));
            case "player_heart": return new Item(p.stacksTo(1)) {
                @Override
                public InteractionResult use(Level level, Player who, InteractionHand hand) {
                    if (who.getHealth() >= who.getMaxHealth()) return InteractionResult.PASS;
                    if (!level.isClientSide()) {
                        who.heal(who.getMaxHealth());
                        level.playSound(null, who.blockPosition(), SoundEvents.PLAYER_LEVELUP, SoundSource.PLAYERS, .5f, 1.4f);
                        who.getItemInHand(hand).consume(1, who);
                    }
                    return InteractionResult.SUCCESS;
                }
            };
            case "player_head": return new Item(p.stacksTo(1).equippable(EquipmentSlot.HEAD));
            case "armor_bronze_chest": return new Item(p.humanoidArmor(ArmorMaterials.COPPER, ArmorType.CHESTPLATE).durability(dur));
            case "armor_bronze_head": return new Item(p.humanoidArmor(ArmorMaterials.COPPER, ArmorType.HELMET).durability(dur));
            case "armor_bronze_arms": return new Item(p.durability(dur).equippable(EquipmentSlot.OFFHAND).attributes(ItemAttributeModifiers.builder()
                    .add(Attributes.ARMOR, new AttributeModifier(YeepMod.id("gauntlets"), 2, AttributeModifier.Operation.ADD_VALUE), EquipmentSlotGroup.OFFHAND).build()));
            default: return new Item(stacks ? p : p.stacksTo(n.startsWith("key") ? 16 : 1));
        }
    }

    // ------------------------------------------------------------------ things that fly
    // They use the vanilla snowball and arrow entities, so players' games already know how to draw them.

    /** Bow and crossbow arrows. kind 1 blows up, kind 2 pulls you to where it lands. */
    static final class Shaft extends ArrowItem {
        private final double damage;
        private final int kind;

        Shaft(Item.Properties p, double damage, int kind) { super(p); this.damage = damage; this.kind = kind; }

        @Override
        public AbstractArrow createArrow(Level level, ItemStack ammo, LivingEntity who, ItemStack weapon) {
            Arrow a = new Arrow(level, who, ammo.copyWithCount(1), weapon) {
                @Override
                protected void onHit(HitResult hit) {
                    super.onHit(hit);
                    if (!(level() instanceof ServerLevel s) || hit.getType() == HitResult.Type.MISS) return;
                    if (kind == 1) { boom(s, this, position(), 2.2f, false); discard(); }
                    if (kind == 2 && hit instanceof BlockHitResult && getOwner() instanceof LivingEntity o) {
                        Vec3 d = position().subtract(o.position());
                        double len = d.length();
                        if (len > 1.5 && len < 80) {
                            Vec3 v = d.scale(Math.min(3.2, .35 + len * .13) / len);
                            o.setDeltaMovement(v.x, v.y + .25 + Math.min(.45, len * .02), v.z);
                            o.hurtMarked = true;
                            o.resetFallDistance();
                            s.playSound(null, o.blockPosition(), SoundEvents.FISHING_BOBBER_RETRIEVE, SoundSource.PLAYERS, 1f, .7f);
                        }
                    }
                }
            };
            a.setBaseDamage(damage);
            return a;
        }
    }

    static void boom(ServerLevel s, net.minecraft.world.entity.Entity by, Vec3 at, float power, boolean blocks) {
        s.playSound(null, at.x, at.y, at.z, GoDeepSounds.BOOM, SoundSource.PLAYERS, 1.5f, 1f);
        s.explode(by, at.x, at.y, at.z, power, blocks ? Level.ExplosionInteraction.TNT : Level.ExplosionInteraction.NONE);
    }

    /** Thrown bombs: with a fuse they stick where they land and wait, without one they go off on impact. */
    static final class Bomb extends Item {
        private final int fuse;
        private final float power, speed;
        private final boolean blocks;

        Bomb(Item.Properties p, int fuse, float power, boolean blocks, float speed) { super(p); this.fuse = fuse; this.power = power; this.blocks = blocks; this.speed = speed; }

        @Override
        public InteractionResult use(Level level, Player who, InteractionHand hand) {
            ItemStack held = who.getItemInHand(hand);
            if (level instanceof ServerLevel s) {
                Snowball b = new Snowball(level, who, held.copyWithCount(1)) {
                    private int left = fuse;

                    @Override
                    public void tick() {
                        super.tick();
                        if (fuse > 0 && level() instanceof ServerLevel w && !isRemoved() && --left <= 0) go(w);
                    }

                    @Override protected void onHitEntity(EntityHitResult hit) {}

                    @Override
                    protected void onHit(HitResult hit) {
                        if (!(level() instanceof ServerLevel w)) return;
                        if (fuse == 0) go(w);
                        else if (hit instanceof BlockHitResult h) {
                            setNoGravity(true);
                            setDeltaMovement(Vec3.ZERO);
                            setPos(h.getLocation().add(Vec3.atLowerCornerOf(h.getDirection().getUnitVec3i()).scale(.05)));
                        }
                    }

                    private void go(ServerLevel w) {
                        discard();
                        boom(w, this, position().add(0, .1, 0), power, blocks);
                    }
                };
                b.shootFromRotation(who, who.getXRot(), who.getYRot(), 0, speed, .5f);
                s.addFreshEntity(b);
                s.playSound(null, who.blockPosition(), fuse > 0 ? SoundEvents.TNT_PRIMED : SoundEvents.SNOWBALL_THROW, SoundSource.PLAYERS, .7f, 1f);
                who.awardStat(Stats.ITEM_USED.get(this));
                who.getCooldowns().addCooldown(held, 15);
                held.consume(1, who);
            }
            return InteractionResult.SUCCESS;
        }
    }

    /** Musket (one shot, slow) and assault rifle (hold to keep firing). */
    static final class Gun extends Item {
        private final String ammo;
        private final float damage;
        private final int wait;

        Gun(Item.Properties p, String ammo, float damage, int wait) { super(p); this.ammo = ammo; this.damage = damage; this.wait = wait; }

        private boolean auto() { return wait < 10; }

        @Override public int getUseDuration(ItemStack s, LivingEntity who) { return auto() ? 72000 : 0; }
        @Override public ItemUseAnimation getUseAnimation(ItemStack s) { return ItemUseAnimation.NONE; }

        @Override
        public InteractionResult use(Level level, Player who, InteractionHand hand) {
            if (!auto()) return fire(level, who, hand) ? InteractionResult.CONSUME : InteractionResult.FAIL;
            who.startUsingItem(hand);
            return InteractionResult.CONSUME;
        }

        @Override
        public void onUseTick(Level level, LivingEntity who, ItemStack s, int left) {
            if (auto() && left % wait == 0 && who instanceof Player p && !fire(level, p, p.getUsedItemHand())) p.releaseUsingItem();
        }

        private boolean fire(Level level, Player who, InteractionHand hand) {
            ItemStack gun = who.getItemInHand(hand);
            Item round = Crates.item(ammo);
            ItemStack a = who.hasInfiniteMaterials() ? new ItemStack(round) : find(who, x -> x.getItem() == round);
            if (a.isEmpty() && auto()) {            // no loose bullets: empty a magazine
                ItemStack mag = find(who, x -> x.getItem() == Crates.item("gd_item_assault_rifle_magazine"));
                if (!mag.isEmpty()) {
                    if (level.isClientSide()) return true;
                    mag.shrink(1);
                    Crates.give(who, new ItemStack(round, 30));
                    a = find(who, x -> x.getItem() == round);
                }
            }
            if (a.isEmpty()) {
                if (!level.isClientSide()) {
                    who.sendOverlayMessage(Component.literal("No ").append(Component.translatable("item.yeepmod." + ammo)));
                    level.playSound(null, who.blockPosition(), SoundEvents.DISPENSER_FAIL, SoundSource.PLAYERS, .5f, 1.4f);
                }
                return false;
            }
            if (level instanceof ServerLevel s) {
                Snowball b = new Snowball(level, who, new ItemStack(round)) {
                    @Override
                    protected void onHitEntity(EntityHitResult hit) {
                        if (level() instanceof ServerLevel w) {
                            hit.getEntity().invulnerableTime = 0;
                            hit.getEntity().hurtServer(w, damageSources().thrown(this, getOwner()), damage);
                        }
                    }

                    @Override protected double getDefaultGravity() { return .005; }

                    @Override public void tick() { super.tick(); if (tickCount > 60) discard(); }
                };
                b.shootFromRotation(who, who.getXRot(), who.getYRot(), 0, 4.5f, auto() ? 1.5f : .4f);
                s.addFreshEntity(b);
                s.playSound(null, who.blockPosition(), SoundEvents.FIREWORK_ROCKET_BLAST, SoundSource.PLAYERS, auto() ? .6f : 1.2f, auto() ? 1.5f : .7f);
                if (!who.hasInfiniteMaterials()) a.shrink(1);
                gun.hurtAndBreak(1, who, hand.asEquipmentSlot());
                if (!auto()) who.getCooldowns().addCooldown(gun, wait);
            }
            return true;
        }

        private static ItemStack find(Player p, Predicate<ItemStack> f) {
            for (int k = 0; k < p.getInventory().getContainerSize(); k++) if (f.test(p.getInventory().getItem(k))) return p.getInventory().getItem(k);
            return ItemStack.EMPTY;
        }
    }

    private GoDeepItems() {}
}
