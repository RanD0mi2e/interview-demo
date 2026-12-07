package com.pzj.assets_management.shared.persistence;

import java.util.Set;

import com.baomidou.mybatisplus.annotation.DbType;
import com.baomidou.mybatisplus.extension.plugins.MybatisPlusInterceptor;
import com.baomidou.mybatisplus.extension.plugins.handler.TenantLineHandler;
import com.baomidou.mybatisplus.extension.plugins.inner.OptimisticLockerInnerInterceptor;
import com.baomidou.mybatisplus.extension.plugins.inner.PaginationInnerInterceptor;
import com.baomidou.mybatisplus.extension.plugins.inner.TenantLineInnerInterceptor;
import com.pzj.assets_management.shared.tenant.TenantContext;
import net.sf.jsqlparser.expression.Expression;
import net.sf.jsqlparser.expression.LongValue;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * MyBatis-Plus 插件。注册顺序按官方要求：多租户 → 分页 → 乐观锁。
 * <p>租户拦截器是第二道防线，第一道是 PostgreSQL 行级安全（RLS）。
 * 集团视图等多租户只读查询，在 Mapper 方法上加 {@code @InterceptorIgnore(tenantLine = "true")}，交给 RLS 过滤。
 */
@Configuration(proxyBeanMethods = false)
public class MybatisPlusConfig {

    /** 没有 tenant_id 列的表，租户拦截器跳过。新增全局表时加到这里。 */
    static final Set<String> GLOBAL_TABLES = Set.of(
            "tenant",
            "event_publication",
            "event_publication_archive",
            "flyway_schema_history");

    /** 单页最多 100 条（技术方案 9.5）。 */
    static final long MAX_PAGE_SIZE = 100;

    @Bean
    MybatisPlusInterceptor mybatisPlusInterceptor() {
        MybatisPlusInterceptor interceptor = new MybatisPlusInterceptor();
        interceptor.addInnerInterceptor(new TenantLineInnerInterceptor(new TenantHandler()));

        PaginationInnerInterceptor pagination = new PaginationInnerInterceptor(DbType.POSTGRE_SQL);
        pagination.setMaxLimit(MAX_PAGE_SIZE);
        interceptor.addInnerInterceptor(pagination);

        interceptor.addInnerInterceptor(new OptimisticLockerInnerInterceptor());
        return interceptor;
    }

    static class TenantHandler implements TenantLineHandler {

        @Override
        public Expression getTenantId() {
            // 没有租户或处于集团视图时直接失败，不允许静默查全表
            long tenantId = TenantContext.singleTenantId().orElseThrow(() -> new IllegalStateException(
                    "当前没有唯一的租户上下文；多租户只读查询请在 Mapper 上使用 @InterceptorIgnore(tenantLine = \"true\")"));
            return new LongValue(tenantId);
        }

        @Override
        public String getTenantIdColumn() {
            return "tenant_id";
        }

        @Override
        public boolean ignoreTable(String tableName) {
            return GLOBAL_TABLES.contains(tableName.toLowerCase());
        }
    }
}
