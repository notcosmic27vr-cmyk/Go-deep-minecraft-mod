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

    @Override public boolean isRandomlyTicking(BlockState s) { return s.getValue(part()) == 0 && TiltBlock.tall(s); }
    @Override public void randomTick(BlockState s, net.minecraft.server.level.ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource r) { TiltBlock.complete(level, pos, s, part()); }
    @Override public long getSeed(BlockState s, BlockPos pos) { return TiltBlock.look(s, pos, part()); }

    @Override
    public void onPlace(BlockState s, Level level, BlockPos pos, BlockState was, boolean moved) {
        super.onPlace(s, level, pos, was, moved);
        if (!level.isClientSide() && was.getBlock() != this && isRandomlyTicking(s)) level.scheduleTick(pos, this, 2);
    }

    @Override
    public void tick(BlockState s, net.minecraft.server.level.ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource r) { TiltBlock.complete(level, pos, s, part()); }
}
