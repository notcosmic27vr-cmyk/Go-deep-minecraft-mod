package lukas.yeepmod;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/** OpenShapeBlock that can hold items. */
public class StoreChest extends OpenShapeBlock implements EntityBlock {
    public StoreChest(BlockBehaviour.Properties p, String shape) { super(p, shape); }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState s) {
        return s.getValue(part()) == 0 && Store.slots(this) > 0 ? new Store(pos, s) : null;
    }
}
