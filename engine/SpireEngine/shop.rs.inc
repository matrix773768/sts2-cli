impl RunManager {
    /// Only expose merchandise after this room opens.
    pub fn engine_shop(&self) -> Option<&crate::shop::ShopInventory> {
        self.shop_inventory.as_ref().filter(|_| self.phase() == Phase::Shop)
    }
}
