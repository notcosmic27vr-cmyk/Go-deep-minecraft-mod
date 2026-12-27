package lukas.yeepmod;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/** OpenShapeBlock that can hold items: chests, smart storage, furnaces, the mixing table. */
public class StoreChest extends OpenShapeBlock implements EntityBlock {
    public StoreChest(BlockBehaviour.Properties p, String shape) { super(p, shape); }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState s) {
        if (s.getValue(part()) != 0) return null;
        return Store.slots(this) > 0 ? new Store(pos, s) : Machine.kind(this) >= 0 ? new Machine(pos, s) : null;
    }

    @Override
    @SuppressWarnings("unchecked")
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState s, BlockEntityType<T> t) {
        return t == Machine.type && !level.isClientSide() ? (BlockEntityTicker<T>) (BlockEntityTicker<Machine>) Machine::tick : null;
    }
}
