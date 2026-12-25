package com.twixrpg.donateshop;

import io.papermc.paper.event.player.PlayerInventorySlotChangeEvent;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;

/** Apply the same models to actual TwixRPGItems rewards, including older purchases. */
final class ShopItems implements Listener {
    private static final NamespacedKey ITEM_ID = new NamespacedKey("twixrpgitems", "item_id");
    private final DonateShopPlugin plugin;

    ShopItems(DonateShopPlugin plugin) {
        this.plugin = plugin;
    }

    private NamespacedKey missingModel(ItemStack item) {
        if (item == null || !item.hasItemMeta()) return null;
        String id = item.getPersistentDataContainer().get(ITEM_ID, PersistentDataType.STRING);
        if (id == null) return null;
        Material material = item.getType();
        String model = switch (id) {
            case "amethyst_pickaxe" -> material == Material.NETHERITE_PICKAXE ? "pickaxe" : null;
            case "labrys" -> material == Material.NETHERITE_AXE ? "axe" : null;
            case "farm_sword" -> material == Material.NETHERITE_SWORD ? "sword" : null;
            case "storage_cell_basic" -> material == Material.SENTRY_ARMOR_TRIM_SMITHING_TEMPLATE ? "cell_basic" : null;
            case "storage_cell_advanced" -> material == Material.DUNE_ARMOR_TRIM_SMITHING_TEMPLATE ? "cell_advanced" : null;
            case "storage_cell_hybrid" -> material == Material.SPIRE_ARMOR_TRIM_SMITHING_TEMPLATE ? "cell_hybrid" : null;
            case "storage_cell_perfect" -> material == Material.RIB_ARMOR_TRIM_SMITHING_TEMPLATE ? "cell_perfect" : null;
            default -> null;
        };
        if (model == null) return null;
        var key = new NamespacedKey("donateshop", "shop/" + model);
        return key.equals(item.getItemMeta().getItemModel()) ? null : key;
    }

    private void apply(Player player, int slot) {
        var inventory = player.getInventory();
        var item = inventory.getItem(slot);
        var key = missingModel(item);
        if (key == null) return;
        item.editMeta(meta -> meta.setItemModel(key));
        inventory.setItem(slot, item);
    }

    @EventHandler
    public void join(PlayerJoinEvent event) {
        var player = event.getPlayer();
        for (int i = 0; i < player.getInventory().getSize(); i++) apply(player, i);
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void changed(PlayerInventorySlotChangeEvent event) {
        if (missingModel(event.getNewItemStack()) == null) return;
        var player = event.getPlayer();
        int slot = event.getSlot();
        Bukkit.getScheduler().runTask(plugin, () -> {
            if (player.isOnline() && slot >= 0 && slot < player.getInventory().getSize()) apply(player, slot);
        });
    }
}
