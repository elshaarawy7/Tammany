import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:gap/gap.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/router/home_router.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';
import 'package:tamenny/core/widgets/custom_batton.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';
import 'package:tamenny/feat/first_aid/presentation/cubit/first_aid_cubit.dart';
import 'package:tamenny/feat/first_aid/presentation/cubit/first_aid_state.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_case_card.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_header.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_search_bar.dart';

/// Main body of the First Aid Library screen with live search and cases list.
class FirstAidPageBody extends StatefulWidget {
  const FirstAidPageBody({
    super.key,
    this.onItemTap,
  });

  final ValueChanged<FirstAidItem>? onItemTap;

  @override
  State<FirstAidPageBody> createState() => _FirstAidPageBodyState();
}

class _FirstAidPageBodyState extends State<FirstAidPageBody> {
  final TextEditingController _searchController = TextEditingController();

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const FirstAidHeader(),
        Expanded(
          child: Align(
            alignment: Alignment.topCenter,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(20, 16, 20, 0),
                    child: FirstAidSearchBar(
                      controller: _searchController,
                      onChanged: (query) =>
                          context.read<FirstAidCubit>().search(query),
                    ),
                  ),
                  const Gap(20),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 20),
                    child: Text(
                      'كل الحالات',
                      style: AppFonts.cairoBold.copyWith(
                        color: AppColors.textPrimary,
                        fontSize: 16,
                      ),
                    ),
                  ),
                  const Gap(12),
                  Expanded(
                    child: BlocBuilder<FirstAidCubit, FirstAidState>(
                      builder: (context, state) {
                        if (state is FirstAidInitial ||
                            state is FirstAidLoading) {
                          return const Center(
                            child: CircularProgressIndicator(
                              color: AppColors.primary,
                            ),
                          );
                        }

                        if (state is FirstAidError) {
                          return _FirstAidErrorState(
                            message: state.message,
                            onRetry: () => context
                                .read<FirstAidCubit>()
                                .loadFirstAidItems(),
                          );
                        }

                        if (state is FirstAidLoaded) {
                          if (state.filteredItems.isEmpty) {
                            return const _FirstAidEmptyState();
                          }

                          return ListView.separated(
                            physics: const BouncingScrollPhysics(),
                            padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
                            itemCount: state.filteredItems.length,
                            separatorBuilder: (_, _) => const Gap(10),
                            itemBuilder: (context, index) {
                              final item = state.filteredItems[index];
                              return FirstAidCaseCard(
                                item: item,
                                onTap: () {
                                  if (widget.onItemTap != null) {
                                    widget.onItemTap!(item);
                                  } else {
                                    context.push(
                                      HomeRouter.firstAidDetailsPage,
                                      extra: item,
                                    );
                                  }
                                },
                              );
                            },
                          );
                        }

                        return const SizedBox.shrink();
                      },
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _FirstAidEmptyState extends StatelessWidget {
  const _FirstAidEmptyState();

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 64,
              height: 64,
              decoration: const BoxDecoration(
                color: AppColors.primaryLight,
                shape: BoxShape.circle,
              ),
              child: const Icon(
                Icons.search_off_rounded,
                color: AppColors.primary,
                size: 32,
              ),
            ),
            const Gap(14),
            Text(
              'لا توجد حالات مطابقة لبحثك',
              textAlign: TextAlign.center,
              style: AppFonts.cairoBold.copyWith(
                color: AppColors.textPrimary,
                fontSize: 15,
              ),
            ),
            const Gap(4),
            Text(
              'جرّب البحث بكلمة أخرى مثل حرق أو جرح أو اختناق',
              textAlign: TextAlign.center,
              style: AppFonts.cairoRegular.copyWith(
                color: AppColors.textSecondary,
                fontSize: 13,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _FirstAidErrorState extends StatelessWidget {
  const _FirstAidErrorState({
    required this.message,
    required this.onRetry,
  });

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 360),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                message,
                textAlign: TextAlign.center,
                style: AppFonts.cairoMedium.copyWith(
                  color: AppColors.textPrimary,
                  fontSize: 14,
                ),
              ),
              const Gap(16),
              CustomButton(
                text: 'إعادة المحاولة',
                onPressed: onRetry,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
