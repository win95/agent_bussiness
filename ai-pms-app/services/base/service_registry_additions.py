# app/services/base/service_registry.py - ADDITION
# Add these methods to the existing ServiceRegistry class

async def get_group_reservation_service(self) -> GroupReservationService:
    """Get or create group reservation service"""
    return await self.get_or_create_service(
        "group_reservations", 
        lambda: GroupReservationService()
    )

async def get_inventory_service(self) -> InventoryControlService:
    """Get or create inventory control service"""
    return await self.get_or_create_service(
        "inventory_control", 
        lambda: InventoryControlService()
    )

# Add to service_map in __init__ method:
# "group_reservations": GroupReservationService,
# "inventory_control": InventoryControlService,